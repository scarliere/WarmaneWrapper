"""Async Python SDK for public Warmane data."""
import asyncio
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from scripts.all_possible_data.api_client import WEB, Client as Collector
from warmane_tools import analysis
from warmane_tools.provider import (
    RAIDING, SECTIONS, UWU, Failure, Request, segment, validate_character, validate_uwu,
)
from warmane_tools.store import Store


DEFAULT_REALM = "Icecrown"


class WarmaneError(Exception):
    """A provider or local storage failure."""


class CacheMiss(WarmaneError):
    """The provider has no cached snapshot. Character existence is unknown."""


class AccessDenied(WarmaneError):
    """An origin refused access or presented a challenge."""


class RateLimited(WarmaneError):
    """A provider is throttled or another process is using this origin."""


class InvalidResponse(WarmaneError):
    """The response could not be interpreted safely."""


class DataUnavailable(WarmaneError):
    """Requested data is absent or the provider could not be reached."""


@dataclass(frozen=True, slots=True)
class Equipment:
    index: int
    item_id: int
    enchant_id: int | None
    gem_ids: tuple[int | None, ...]
    transmog_id: int | None


@dataclass(frozen=True, slots=True)
class TalentBuild:
    name: str | None
    talent_string: str
    ranks: tuple[int, ...]

    @property
    def points(self) -> int:
        return sum(self.ranks)


@dataclass(frozen=True, slots=True)
class Character:
    name: str
    realm: str
    level: int | None
    character_class: str | None
    race: str | None
    guild: str | None
    gearscore: int | None
    average_item_level: float | None
    equipment: tuple[Equipment, ...] | None
    talents: dict[str, TalentBuild] | None
    updated_at: str | None
    issues: tuple[str, ...]
    raw: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Achievement:
    id: int
    title: str | None
    raid: str | None
    size: int | None
    difficulty: str | None
    earned: bool | None
    earned_date: str | None


@dataclass(frozen=True, slots=True)
class Progression:
    available: bool
    complete: bool
    achievements: tuple[Achievement, ...]
    updated_at: str | None
    issues: tuple[str, ...]


def _optional(value, kind):
    if value is not None and (not isinstance(value, kind) or isinstance(value, bool)):
        raise ValueError("Unexpected field type")
    return value


def _character(data, issues):
    identity = data["character"]
    guild = identity.get("guild")
    if isinstance(guild, dict):
        guild = guild.get("name")
    equipment = None
    if isinstance(data.get("items"), list):
        items = []
        for index, item in enumerate(data["items"]):
            if not item or item.get("itemId") in (None, 0):
                continue
            items.append(Equipment(index, _optional(item["itemId"], int),
                                   _optional(item.get("enchantId"), int),
                                   tuple(_optional(item.get(f"gemId{i}"), int) for i in (1, 2, 3)),
                                   _optional(item.get("transmogId"), int)))
        equipment = tuple(items)
    talents = None
    if isinstance(data.get("talents"), dict):
        talents = {}
        for key, build in data["talents"].items():
            if not build or not build.get("talentString"):
                continue
            encoded = build["talentString"]
            ranks = tuple(node["rank"] for node in analysis.decode_talents(encoded))
            talents[key] = TalentBuild(_optional(build.get("name"), str), encoded, ranks)
    return Character(identity["name"], identity["realm"], _optional(identity.get("level"), int),
                     _optional(identity.get("class"), str), _optional(identity.get("race"), str),
                     _optional(guild, str), _optional(identity.get("gearScore"), int),
                     _optional(identity.get("averageItemLevel"), (int, float)), equipment, talents,
                     data.get("updatedAt"), tuple(issues), data)


def _progression(data, issues):
    awards = {}
    if data["available"]:
        for group in data["groups"]:
            for size in group.get("raidSizes", []):
                for award in size.get("achievements", []):
                    aid = award["id"]
                    if type(aid) is not int or type(award.get("earned")) not in (bool, type(None)):
                        raise ValueError("Invalid achievement")
                    if aid not in awards or award.get("earned") is True:
                        awards[aid] = Achievement(aid, _optional(award.get("title"), str),
                            _optional(award.get("raid"), str), _optional(size.get("raidSize"), int),
                            _optional(award.get("difficulty"), str), award.get("earned"),
                            _optional(award.get("earnedDate"), str))
    return Progression(data["available"], data["complete"], tuple(awards.values()),
                       data.get("updatedAt"), tuple(issues))


class WarmaneClient:
    """Reuse one client per event loop. Close with async with or await aclose()."""

    def __init__(self, database: str | Path | None = None, *, realm: str = DEFAULT_REALM):
        segment(realm)
        self.realm = realm
        self._database = database
        self._store = None
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(25, connect=8), trust_env=False,
                                       follow_redirects=False, headers={"User-Agent": "WarmaneWrapper/1.0"})
        self._lock = asyncio.Lock()
        self._blocked = {}
        self._inflight = {}
        self._closed = False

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

            def finished(done):
                self._inflight.pop(key, None)
                if not done.cancelled():
                    done.exception()  # The only waiting bot command may have been cancelled.

            task.add_done_callback(finished)
        return await asyncio.shield(task)

    async def _load(self, base, path, parse):
        try:
            async with self._lock:
                if self._store is None:
                    self._store = await asyncio.to_thread(Store, self._database)
                request = Request(self._store, base, path, self._blocked)
                body = await asyncio.to_thread(request.begin)
                if body is None:
                    try:
                        if request.wait:
                            await asyncio.sleep(request.wait)
                        self._http.cookies.clear()
                        body = request.accept(await self._http.get(request.url))
                    finally:
                        await asyncio.to_thread(request.release)
                issues = []
                result = await asyncio.to_thread(parse, body, issues)
                if not issues and request.pending:
                    await asyncio.to_thread(self._store.save, request.pending)
                return result
        except Failure as exc:
            kind = {"cache_miss": CacheMiss, "denied": AccessDenied, "throttled": RateLimited,
                    "invalid": InvalidResponse}.get(exc.status, DataUnavailable)
            raise kind(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise DataUnavailable("Network request failed") from exc
        except (sqlite3.Error, OSError) as exc:
            raise WarmaneError("Local storage unavailable") from exc
        except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            raise InvalidResponse("Unexpected provider response") from exc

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

    async def get_character(self, name: str, realm: str | None = None) -> Character:
        return await self._section(name, realm, "snapshot")

    async def get_equipment(self, name: str, realm: str | None = None) -> tuple[Equipment, ...]:
        items = (await self.get_character(name, realm)).equipment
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


async def get_character(name: str, realm: str = DEFAULT_REALM) -> Character:
    """Look up one character and close the client. Reuse WarmaneClient for a bot."""
    async with WarmaneClient(realm=realm) as client:
        return await client.get_character(name)
