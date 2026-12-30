"""Async Python SDK for public Warmane data."""
import asyncio
import json
import logging
import math
from collections import Counter
from collections.abc import Iterable
import sqlite3
from pathlib import Path
from typing import Any

import httpx

from scripts.all_possible_data.api_client import ARM, WEB, Client as Collector
from warmane_tools import __version__, analysis
from warmane_tools.models import (
    Achievement, Character, Equipment, Guild, GuildMember, Progression, TalentBuild, _character, _progression,
)
from warmane_tools.provider import (
    RAIDING, SECTIONS, UWU, Failure, Request, segment, validate_character, validate_uwu,
)
from warmane_tools.store import Store


log = logging.getLogger("warmane.sdk")
DEFAULT_REALM = "Icecrown"


class WarmaneError(Exception):
    """A provider or local storage failure."""


class CacheMiss(WarmaneError):
    """The provider has no cached snapshot. Character existence is unknown."""


class AccessDenied(WarmaneError):
    """An origin refused access or presented a challenge."""


class RateLimited(WarmaneError):
    """A provider is throttled or another process is using this origin."""


class QueueFull(RateLimited):
    """The local waiting queue for this origin is at capacity."""


class InvalidResponse(WarmaneError):
    """The response could not be interpreted safely."""


class DataUnavailable(WarmaneError):
    """Requested data is absent or the provider could not be reached."""


class RequestTimeout(DataUnavailable):
    """The upstream HTTP request exceeded its time budget."""


class WarmaneClient:
    """Reuse one client per event loop. Close with async with or await aclose()."""

    def __init__(self, database: str | Path | None = None, *, realm: str = DEFAULT_REALM,
                 max_queue: int = 8, timeout: float = 25):
        segment(realm)
        if type(max_queue) is not int or max_queue < 0:
            raise ValueError("max_queue must be a nonnegative integer")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a positive finite number")
        self.realm = realm
        self._max_queue = max_queue
        self._timeout = timeout
        self._database = database
        self._store = None
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=min(8, timeout)), trust_env=False,
                                       follow_redirects=False, headers={"User-Agent": f"WarmaneWrapper/{__version__}"})
        self._db_lock = asyncio.Lock()
        self._locks = {base: asyncio.Lock() for base in (RAIDING, UWU, WEB, ARM)}
        self._pending: Counter[str] = Counter()
        self._counts = dict(hits=0, misses=0, coalesced=0, rejected=0, timeouts=0)
        self._blocked: dict[str, tuple[str, str]] = {}
        self._inflight: dict[tuple[str, str], asyncio.Task[Any]] = {}
        self._closed = False

    def cache_info(self) -> dict[str, int]:
        """Return per-client counters and current network queue sizes."""
        active = sum(count > 0 for count in self._pending.values())
        return dict(self._counts, active=active, queued=sum(self._pending.values()) - active)

    async def __aenter__(self):
        if self._closed:
            raise RuntimeError("Client closed")
        return self

    async def __aexit__(self, *args):
        await self.aclose()

    async def aclose(self) -> None:
        self._closed = True
        if self._inflight:
            await asyncio.gather(*(asyncio.shield(t) for t in self._inflight.values()), return_exceptions=True)
        await self._http.aclose()
        if self._store is not None:
            await asyncio.to_thread(self._store.db.close)
            self._store = None

    async def _read(self, base, path, parse):
        if self._closed:
            raise RuntimeError("Client closed")
        key = (base, path)
        task = self._inflight.get(key)
        if task is None:
            task = asyncio.create_task(self._load(base, path, parse))
            self._inflight[key] = task

            started = asyncio.get_running_loop().time()

            def finished(done):
                self._inflight.pop(key, None)
                error = None if done.cancelled() else done.exception()
                outcome = "cancelled" if done.cancelled() else type(error).__name__ if error else "ok"
                log.debug("warmane.read", extra={
                    "provider": base, "outcome": outcome,
                    "elapsed_ms": round((done.get_loop().time() - started) * 1000),
                    "queued": self.cache_info()["queued"],
                })

            task.add_done_callback(finished)
        else:
            self._counts["coalesced"] += 1
        return await asyncio.shield(task)

    async def _load(self, base, path, parse):
        try:
            async with self._db_lock:
                if self._store is None:
                    self._store = await asyncio.to_thread(Store, self._database)
                request = Request(self._store, base, path, self._blocked)
                # A busy origin must not delay a fresh cache hit, even when its queue is full.
                cached = await asyncio.to_thread(self._store.cached, request.url) if self._pending[base] else None
            if cached:
                self._counts["hits"] += 1
                return await asyncio.to_thread(parse, cached[1], [])
            if self._pending[base] > self._max_queue:
                self._counts["rejected"] += 1
                raise QueueFull("Local provider queue full")
            self._pending[base] += 1
            try:
                async with self._locks[base]:
                    async with self._db_lock:
                        body = await asyncio.to_thread(request.begin, self._timeout)
                    if body is None:
                        self._counts["misses"] += 1
                        try:
                            if request.wait:
                                await asyncio.sleep(request.wait)
                            self._http.cookies.clear()
                            response = await asyncio.wait_for(self._http.get(request.url), self._timeout)
                            body = request.accept(response)
                        finally:
                            async with self._db_lock:
                                await asyncio.to_thread(request.release)
                    else:
                        self._counts["hits"] += 1
            finally:
                self._pending[base] -= 1
            issues = []
            result = await asyncio.to_thread(parse, body, issues)
            if not issues and request.pending:
                async with self._db_lock:
                    await asyncio.to_thread(self._store.save, request.pending)
            return result
        except Failure as exc:
            kind = {"cache_miss": CacheMiss, "denied": AccessDenied, "throttled": RateLimited,
                    "invalid": InvalidResponse}.get(exc.status, DataUnavailable)
            raise kind(str(exc)) from exc
        except (asyncio.TimeoutError, httpx.TimeoutException) as exc:
            self._counts["timeouts"] += 1
            raise RequestTimeout("Provider request timed out") from exc
        except httpx.HTTPError as exc:
            raise DataUnavailable("Network request failed") from exc
        except (sqlite3.Error, OSError) as exc:
            raise WarmaneError("Local storage unavailable") from exc
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError, OverflowError) as exc:
            raise InvalidResponse("Unexpected provider response") from exc

    async def get_guild(self, name: str, realm: str | None = None) -> Guild:
        """Return the public guild summary and visible members in one read."""
        realm = self.realm if realm is None else realm
        path = f"guild/{segment(name)}/{segment(realm)}/summary"

        def parse(body, issues):
            data = analysis.guild_profile(body, name, realm)
            for member in data["members"]:
                if member["professions"] is not None:
                    member["professions"] = tuple(member["professions"])
            data["members"] = tuple(GuildMember(**member) for member in data["members"])
            return Guild(**data)

        return await self._read(ARM, path, parse)

    async def get_guild_roster(self, name: str, realm: str | None = None) -> tuple[GuildMember, ...]:
        """Require a matching roster count. Use get_guild to inspect partial results."""
        guild = await self.get_guild(name, realm)
        if not guild.complete:
            raise DataUnavailable("Incomplete guild roster. Use get_guild for visible members.")
        return guild.members

    async def _section(self, name, realm, section):
        realm = self.realm if realm is None else realm
        path = f"character/{segment(name)}/{segment(realm)}{SECTIONS[section]}"

        def parse(body, issues):
            data = json.loads(body)
            validate_character(data, {"name": name, "realm": realm}, section, issues)
            json.dumps(data, allow_nan=False)
            if section == "snapshot":
                return _character(data, issues)
            if section == "progression":
                return _progression(data, issues)
            return data

        return await self._read(RAIDING, path, parse)

    async def get_character(self, name: str, realm: str | None = None, *,
                            include_stats: bool = False) -> Character:
        player = await self._section(name, realm, "snapshot")
        # Enrich after the shared read so concurrent callers can request different views.
        return await asyncio.to_thread(player.with_equipment_stats) if include_stats else player

    async def get_characters(self, names: Iterable[str], realm: str | None = None, *,
                             include_stats: bool = False) -> dict[str, Character | WarmaneError]:
        """Look up distinct names in order, retaining individual failures."""
        if isinstance(names, str):
            raise ValueError("Pass an iterable of names, not a single name")
        unique = list(dict.fromkeys(names))
        for name in unique:
            segment(name)
        results = {}
        # Bound task creation as well as the network queue for large rosters.
        size = self._max_queue + 1
        for offset in range(0, len(unique), size):
            batch = unique[offset:offset + size]
            values = await asyncio.gather(*(self.get_character(n, realm, include_stats=include_stats)
                                            for n in batch),
                                          return_exceptions=True)
            for name, value in zip(batch, values):
                if isinstance(value, BaseException) and not isinstance(value, WarmaneError):
                    raise value
                results[name] = value
        return results

    async def get_equipment(self, name: str, realm: str | None = None, *,
                            include_stats: bool = False) -> tuple[Equipment, ...]:
        items = (await self.get_character(name, realm, include_stats=include_stats)).equipment
        if items is None:
            raise DataUnavailable("Equipment missing from snapshot")
        return items

    async def get_talents(self, name: str, realm: str | None = None) -> dict[str, TalentBuild]:
        talents = (await self.get_character(name, realm)).talents
        if talents is None:
            raise DataUnavailable("Talents missing from snapshot")
        return talents

    async def get_progression(self, name: str, realm: str | None = None) -> Progression:
        return await self._section(name, realm, "progression")

    async def get_achievements(self, name: str, realm: str | None = None) -> tuple[Achievement, ...]:
        progress = await self.get_progression(name, realm)
        if not progress.available:
            raise DataUnavailable("Achievements unavailable")
        return progress.achievements

    async def get_stats(self, name: str, realm: str | None = None) -> dict[str, Any]:
        return (await self._section(name, realm, "stats"))["stats"]

    async def get_gearsets(self, name: str, realm: str | None = None) -> list[dict[str, Any]]:
        return (await self._section(name, realm, "gearsets"))["gearSets"]

    async def get_uwu_logs(self, name: str, realm: str | None = None, spec: int | None = None) -> dict[str, Any]:
        """Fetch boss summaries. Without a spec, use the snapshot's cached best UwU spec."""
        realm = self.realm if realm is None else realm
        if spec is None:
            rank = (await self.get_character(name, realm)).raw.get("uwuLogs")
            if not rank or str(rank.get("specId")) not in ("1", "2", "3"):
                raise DataUnavailable("No cached UwU spec. Supply spec=1, 2 or 3")
            spec = int(rank["specId"])
        if type(spec) is not int or spec not in (1, 2, 3):
            raise ValueError("Expected UwU spec 1, 2 or 3")

        def parse(body, issues):
            data = json.loads(body)
            validate_uwu(data, name, realm)
            return data

        return await self._read(UWU, f"character/{segment(realm)}/{segment(name)}/{spec}", parse)

    async def get_population(self) -> dict[str, Any]:
        def parse(body, issues):
            page = Collector.parse_page(body, "", WEB)
            reader = _PopulationReader(issues)
            return dict(reader.population(page), issues=issues)

        return await self._read(WEB, "", parse)

    async def compare_characters(self, name1: str, name2: str, realm: str | None = None,
                                 other_realm: str | None = None) -> dict[str, Any]:
        realm = self.realm if realm is None else realm
        second = realm if other_realm is None else other_realm
        segment(name2)
        segment(second)
        left = await self.get_character(name1, realm)
        right = await self.get_character(name2, second)
        return {"left": left, "right": right, "differences": analysis.compare(left.raw, right.raw)}


class _PopulationReader(Collector):
    def __init__(self, issues):
        self.errors = issues


async def get_character(name: str, realm: str = DEFAULT_REALM, *, include_stats: bool = False) -> Character:
    """Look up one character and close the client. Reuse WarmaneClient for a bot."""
    async with WarmaneClient(realm=realm) as client:
        return await client.get_character(name, include_stats=include_stats)
