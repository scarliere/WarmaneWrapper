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
from warmane_tools.errors import ClientClosed, ErrorCode, IdentityMismatch, InvalidInput, WarmaneError
from warmane_tools.models import (
    Achievement, Character, Equipment, Guild, GuildMember, Progression, TalentBuild, _character, _progression,
)
from warmane_tools.provider import (
    RAIDING, SECTIONS, UWU, Failure, Request, segment, validate_character, validate_uwu,
)
from warmane_tools.store import Store


log = logging.getLogger("warmane.sdk")
DEFAULT_REALM = "Icecrown"


class CacheMiss(WarmaneError):
    """Neither Raiding nor Armory supplied a profile. Character existence is unknown."""
    default_code = ErrorCode.MAIEV


class AccessDenied(WarmaneError):
    """An origin refused access or presented a challenge."""
    default_code = ErrorCode.GARROSH


class RateLimited(WarmaneError):
    """A provider or local reservation is busy. retry_after is in seconds when known."""
    default_code = ErrorCode.NOZDORMU

    def __init__(self, *args, retry_after: int | None = None, code: ErrorCode | None = None):
        super().__init__(*args, code=code)
        self.retry_after = retry_after


class QueueFull(RateLimited):
    """The local waiting queue for this origin is at capacity."""
    default_code = ErrorCode.GALLYWIX


class InvalidResponse(WarmaneError):
    """The response could not be interpreted safely."""
    default_code = ErrorCode.YSERA


class DataUnavailable(WarmaneError):
    """Requested data is absent or the provider could not be reached."""
    default_code = ErrorCode.SYLVANAS


class RequestTimeout(DataUnavailable):
    """The upstream HTTP request exceeded its time budget."""
    default_code = ErrorCode.JAINA


class WarmaneClient:
    """Reuse one client per event loop. Close with async with or await aclose()."""

    def __init__(self, database: str | Path | None = None, *, realm: str = DEFAULT_REALM,
                 max_queue: int = 8, timeout: float = 25):
        segment(realm)
        if type(max_queue) is not int or max_queue < 0:
            raise InvalidInput("max_queue must be a nonnegative integer", code=ErrorCode.MEDIVH)
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise InvalidInput("timeout must be a positive finite number", code=ErrorCode.MEDIVH)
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
        self._blocked: dict[str, tuple[str, str, float]] = {}
        self._inflight: dict[tuple[str, str], asyncio.Task[Any]] = {}
        self._closed = False

    def cache_info(self) -> dict[str, int]:
        """Return per-client counters and current network queue sizes."""
        active = sum(count > 0 for count in self._pending.values())
        return dict(self._counts, active=active, queued=sum(self._pending.values()) - active)

    async def __aenter__(self):
        if self._closed:
            raise ClientClosed()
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
            raise ClientClosed()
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
                raise QueueFull("Local request queue is full. Retry when a pending lookup finishes.")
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
            if exc.status == "throttled":
                raise RateLimited(str(exc), retry_after=exc.retry_after, code=exc.code) from None
            kind = {"cache_miss": CacheMiss, "denied": AccessDenied,
                    "invalid": InvalidResponse}.get(exc.status, DataUnavailable)
            raise kind(str(exc), code=exc.code) from None
        except (asyncio.TimeoutError, httpx.TimeoutException) as exc:
            self._counts["timeouts"] += 1
            raise RequestTimeout() from exc
        except httpx.HTTPError as exc:
            raise DataUnavailable(code=ErrorCode.THRALL) from exc
        except (sqlite3.Error, OSError) as exc:
            raise WarmaneError() from exc
        except IdentityMismatch as exc:
            raise InvalidResponse(code=ErrorCode.ONYXIA) from exc
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError, OverflowError) as exc:
            raise InvalidResponse() from exc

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
            raise DataUnavailable("Incomplete guild roster. Use get_guild for visible members.", code=ErrorCode.VARIAN)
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

        try:
            return await self._read(RAIDING, path, parse)
        except CacheMiss as miss:
            # Only the Raiding snapshot endpoint can signal CacheMiss.
            missing = miss.args[0]

        profile = path + "/profile"

        def parse_armory(body, issues):
            page = Collector.parse_page(body, profile, ARM)
            return _character(analysis.armory_snapshot(page, name, realm), issues, "armory")

        try:
            return await self._read(ARM, profile, parse_armory)
        except DataUnavailable as exc:
            if exc.code == ErrorCode.VALEERA.name:
                raise CacheMiss(missing + " Warmane Armory also returned HTTP 404.") from None
            raise

    async def get_character(self, name: str, realm: str | None = None, *,
                            include_stats: bool = False) -> Character:
        player = await self._section(name, realm, "snapshot")
        # Enrich after the shared read so concurrent callers can request different views.
        return await asyncio.to_thread(player.with_equipment_stats) if include_stats else player

    async def get_characters(self, names: Iterable[str], realm: str | None = None, *,
                             include_stats: bool = False) -> dict[str, Character | WarmaneError]:
        """Look up distinct names in order, retaining individual failures."""
        if isinstance(names, str):
            raise InvalidInput("Pass an iterable of names, not a single name")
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
            raise DataUnavailable("Equipment missing from snapshot", code=ErrorCode.MAGNI)
        return items

    async def get_talents(self, name: str, realm: str | None = None) -> dict[str, TalentBuild]:
        talents = (await self.get_character(name, realm)).talents
        if talents is None:
            raise DataUnavailable("Talents missing from snapshot", code=ErrorCode.MALFURION)
        return talents

    async def get_progression(self, name: str, realm: str | None = None) -> Progression:
        return await self._section(name, realm, "progression")

    async def get_achievements(self, name: str, realm: str | None = None) -> tuple[Achievement, ...]:
        progress = await self.get_progression(name, realm)
        if not progress.available:
            raise DataUnavailable("Achievements unavailable", code=ErrorCode.CHO)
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
                raise DataUnavailable("No cached UwU spec. Supply spec=1, 2 or 3", code=ErrorCode.VASHJ)
            spec = int(rank["specId"])
        if type(spec) is not int or spec not in (1, 2, 3):
            raise InvalidInput("Expected UwU spec 1, 2 or 3")

        def parse(body, issues):
            data = json.loads(body)
            validate_uwu(data, name, realm)
            return data

        return await self._read(UWU, f"character/{segment(realm)}/{segment(name)}/{spec}", parse)

    async def get_population(self) -> dict[str, Any]:
        def parse(body, issues):
            page = Collector.parse_page(body, "", WEB)
            reader = _PopulationReader(issues)
            return dict(reader.population(page), issues=[ErrorCode.ANDUIN.message(i) for i in issues])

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
