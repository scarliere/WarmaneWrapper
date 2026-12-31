"""Typed public SDK results and provider payload conversion."""
from dataclasses import dataclass, replace
from typing import Any

from warmane_tools import analysis, gear


@dataclass(frozen=True, slots=True)
class GuildMember:
    name: str
    realm: str
    rank: str | None
    race: str | None
    character_class: str | None
    faction: str | None
    level: int | None
    achievement_points: int | None
    professions: tuple[str, ...] | None


@dataclass(frozen=True, slots=True)
class Guild:
    name: str
    realm: str
    title: str | None
    faction: str | None
    member_count: int
    pve_points: int | None
    guild_master: str | None
    rank_counts: dict[str, int]
    members: tuple[GuildMember, ...]
    complete: bool


@dataclass(frozen=True, slots=True)
class Equipment:
    index: int
    item_id: int
    enchant_id: int | None
    gem_ids: tuple[int | None, ...]
    transmog_id: int | None
    enchant_stats: str | None = None
    gem_stats: tuple[str | None, ...] | None = None
    source: str = "raiding"

    def with_stats(self) -> "Equipment":
        """Return a copy with offline bonus descriptions aligned to gem_ids."""
        return replace(self, enchant_stats=gear.label("enchantStats", self.enchant_id),
                       gem_stats=tuple(gear.label("gemStats", code) for code in self.gem_ids))

    @property
    def item_name(self) -> str | None:
        return gear.label("items", self.item_id)

    @property
    def enchant_name(self) -> str | None:
        return gear.label("enchants", self.enchant_id)

    @property
    def gem_names(self) -> tuple[str | None, ...]:
        return tuple(gear.label("gems", code) for code in self.gem_ids)

    @property
    def transmog_name(self) -> str | None:
        return gear.label("items", self.transmog_id)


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
    source: str = "raiding"

    def with_equipment_stats(self) -> "Character":
        if not self.equipment:
            return self
        return replace(self, equipment=tuple(item.with_stats() for item in self.equipment))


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


def _character(data, issues, source="raiding"):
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
                                   _optional(item.get("transmogId"), int), source=source))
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
                     data.get("updatedAt"), tuple(issues), data, source)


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
