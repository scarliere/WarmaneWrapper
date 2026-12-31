"""Look up public Warmane profiles and read provider records."""
import argparse
import json
import re
import sqlite3
import sys
import time
from threading import Lock
from pathlib import Path

import requests

from warmane_tools.errors import ErrorCode, IdentityMismatch, InvalidInput, WarmaneError
from warmane_tools.models import _character
from warmane_tools.sdk import DEFAULT_REALM
from warmane_tools.store import Store
from warmane_tools import __version__, analysis, gear

from scripts.all_possible_data.api_client import ARM, WEB, Client as Collector

from warmane_tools.provider import RAIDING, SECTIONS, UWU, Failure, Request, segment, validate_character, validate_uwu

REFERENCES = ("gems", "glyphs", "enchants")
PAGES = {"population": "realm.population", "statistics": "realm.statistics",
         "news": "site.news", "devlog": "site.devlog", "streams": "site.streams",
         "forum": "forum.directory", "privacy": "site.policy", "terms": "site.policy",
         "changelog": "site.changelog"}
BOARDS = {"ladder": ("bracket", "battlegroup", "leveltype"),
          "leaderboard": ("type", "realm"), "prestige": ("season",),
          "pveladder": ("realm", "instance", "encounter")}


class _Pages(Collector):
    def __init__(self, client):
        self.client = client
        self.errors = []

    def get(self, path="", base=WEB):
        body = self.client._fetch(base, path)
        return self.parse_page(body, path, base)


class Warmane:
    """Reuse one instance for shared SQLite pacing and caching."""

    def __init__(self, database=None):
        self.store = Store(database)
        self.session = requests.Session()
        self.session.trust_env = False
        self.session.headers["User-Agent"] = f"WarmaneWrapper/{__version__}"
        self._blocked = {}
        self._lock = Lock()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.session.close()
        self.store.db.close()

    def _fetch(self, base, path):
        request = Request(self.store, base, path, self._blocked)
        cached = request.begin()
        if cached is not None:
            self._observed = request.observed
            return cached
        try:
            if request.wait:
                time.sleep(request.wait)
            self.session.cookies.clear()
            response = self.session.get(request.url, timeout=(8, 25), allow_redirects=False)
            body = request.accept(response)
            self._allow_history = request.allow_history
            self._pending.update(request.pending)
            return body
        finally:
            self._observed = request.observed
            request.release()

    def _read(self, resource, key, source, load, track=False):
        with self._lock:
            self._allow_history = True
            self._pending = {}
            self._observed = None
            pages = _Pages(self)
            status, data = "ok", None
            try:
                data = load(pages)
                json.dumps(data, allow_nan=False)
                if pages.errors:
                    status = "partial"
                else:
                    self.store.save(self._pending)
            except requests.Timeout:
                status, data = "unavailable", None
                pages.errors.append(ErrorCode.JAINA.message())
            except requests.RequestException:
                status, data = "unavailable", None
                pages.errors.append(ErrorCode.THRALL.message())
            except (sqlite3.Error, OSError):
                status, data = "unavailable", None
                pages.errors.append(ErrorCode.BOLVAR.message())
            except Failure as exc:
                status = exc.status
                pages.errors.append(exc.code.message(str(exc)))
            except IdentityMismatch:
                status, data = "invalid", None
                pages.errors.append(ErrorCode.ONYXIA.message())
            except (ValueError, KeyError, IndexError, AttributeError, TypeError, RecursionError, OverflowError):
                status, data = "invalid", None
                pages.errors.append(ErrorCode.YSERA.message())
            finally:
                self._pending.clear()
            record = dict(resource=resource, key=key, source=source, evidence="live" if data is not None else None,
                        observedAt=self._observed, sourceUpdatedAt=None, status=status,
                        data=data, issues=pages.errors)
            if track and data and resource in ("character.snapshot", "character.progression"):
                record["sourceUpdatedAt"] = data.get("updatedAt")
                if self._allow_history:
                    try:
                        self.store.track(record)
                    except (sqlite3.Error, OSError):
                        record["status"] = "partial"
                        pages.errors.append(ErrorCode.MURADIN.message())
                else:
                    record["status"] = "partial"
                    pages.errors.append(ErrorCode.ALEXSTRASZA.message())
            # The shared site collector also emits plain-text warnings.
            record["issues"] = [i if i.startswith("[") else ErrorCode.ANDUIN.message(i) for i in pages.errors]
            return record

    def character(self, name, realm, sections=("snapshot",), *, track=False):
        """Read only requested sections. Preserve separate timestamps for UwU ranks."""
        path = "character/" + segment(name) + "/" + segment(realm)
        key = {"name": name, "realm": realm}
        if isinstance(sections, str):
            sections = [sections]
        sections = list(dict.fromkeys(sections))
        if not sections or any(s not in SECTIONS for s in sections):
            raise InvalidInput("Unknown or missing character section")
        records = []
        for section in sections:
            def load(pages):
                payload = json.loads(self._fetch(RAIDING, path + SECTIONS[section]))
                validate_character(payload, key, section, pages.errors)
                return payload

            record = self._read("character." + section, key, "raiding", load, track)
            if section == "snapshot" and record["status"] == "cache_miss":
                def armory(pages):
                    try:
                        page = pages.get(path + "/profile", ARM)
                    except Failure as exc:
                        if exc.code == ErrorCode.VALEERA:
                            raise Failure("cache_miss", str(exc), ErrorCode.MAIEV) from None
                        raise
                    return analysis.armory_snapshot(page, name, realm)

                fallback = self._read("character.snapshot", key, "armory", armory, track)
                if fallback["status"] == "cache_miss":
                    fallback["issues"] = [record["issues"][0] + " Warmane Armory also returned HTTP 404."]
                elif fallback["data"] is None:
                    fallback["issues"] = record["issues"] + fallback["issues"]
                record = fallback
            records.append(record)
            if record["data"] is not None:
                record["sourceUpdatedAt"] = record["data"].get("updatedAt")
                if section == "snapshot":
                    rank = record["data"].pop("uwuLogs", None)
                    if rank:
                        records.append(dict(record, resource="performance.summary", data=rank,
                                            status="ok", issues=[], sourceUpdatedAt=rank.get("updatedAt")))
        return records

    def pvp(self, name, realm):
        path = f"character/{segment(name)}/{segment(realm)}/profile"

        def load(pages):
            summary = analysis.armory_pvp(pages.get(path, ARM), name, realm)
            if summary is None:
                pages.errors.append(ErrorCode.REXXAR.message())
            return summary

        return [self._read("character.pvp", dict(name=name, realm=realm), "armory", load)]

    def uwu(self, name, realm, spec):
        if str(spec) not in ("1", "2", "3"):
            raise InvalidInput("Expected UwU spec 1, 2 or 3")
        path = f"character/{segment(realm)}/{segment(name)}/{spec}"
        def load(pages):
            data = json.loads(self._fetch(UWU, path))
            validate_uwu(data, name, realm)
            return data
        return [self._read("performance.encounter", dict(name=name, realm=realm, spec=int(spec)),
                           "uwu", load)]

    def history(self, name, realm):
        with self._lock:
            snapshots = self.store.observations(name, realm, "character.snapshot")
            awards = self.store.observations(name, realm, "character.progression")
        previous = None
        for row in snapshots:
            current = row.pop("data")
            row["character"] = current["character"]
            row["source"] = current.get("source", "raiding")
            row["changes"] = analysis.compare(previous, current) if previous else None
            previous = current
        seen = set()
        for row in awards:
            summary = analysis.progression(row.pop("data"))
            row["progression"] = summary
            if summary:
                row["firstObservedIds"] = sorted(set(summary["earned"]) - seen)
                seen.update(summary["earned"])
        return {"snapshots": snapshots, "achievements": awards}

    def roster(self, guild, realm=DEFAULT_REALM):
        """Read one public guild summary with its visible member rows."""
        path = f"guild/{segment(guild)}/{segment(realm)}/summary"

        def load(pages):
            data = analysis.guild_profile(self._fetch(ARM, path), guild, realm)
            if not data["complete"]:
                pages.errors.append(ErrorCode.VARIAN.message())
            return data

        return [self._read("guild.roster", dict(guild=guild, realm=realm), "armory", load)]

    def guild(self, guild, realm):
        """Summarize the latest tracked profiles, without crawling a guild."""
        with self._lock:
            names = self.store.guild_members(guild, realm)
        members = []
        for name in names:
            timeline = self.history(name, realm)
            current = timeline["snapshots"][-1]
            awards = timeline["achievements"]
            summary = awards[-1]["progression"] if awards else None
            members.append(dict(character=current["character"], observedAt=current["observedAt"],
                                sourceUpdatedAt=current["sourceUpdatedAt"],
                                progressionUpdatedAt=awards[-1]["sourceUpdatedAt"] if awards else None,
                                earned=len(summary["earned"]) if summary else None,
                                complete=summary["complete"] if summary else None))
        return dict(guild=guild, realm=realm, members=members)

    def compare(self, name, realm, other, other_realm):
        segment(other)
        segment(other_realm)
        left = self.character(name, realm)[0]
        right = self.character(other, other_realm)[0]
        if not left["data"] or not right["data"]:
            return [left, right]
        return dict(left=left["data"]["character"], right=right["data"]["character"],
                    sources=[left["source"], right["source"]],
                    sourceTimes=[left["sourceUpdatedAt"], right["sourceUpdatedAt"]],
                    differences=analysis.compare(left["data"], right["data"]))

    def analyze(self, name, realm, resolve=False, *, include_stats=False):
        snapshot = self.character(name, realm)[0]
        if not snapshot["data"]:
            return [snapshot]
        refs = {}
        if resolve:
            for kind in ("enchants", "gems"):
                ref = self.reference(kind)[0]
                refs[kind] = ref["data"]
                if ref["issues"]:
                    snapshot["issues"].extend(ref["issues"])
        return dict(character=snapshot["data"]["character"], source=snapshot["source"],
                    sourceUpdatedAt=snapshot["sourceUpdatedAt"],
                    issues=snapshot["issues"], **analysis.analyze(snapshot["data"], include_stats=include_stats, **refs))

    def readiness(self, name, realm, minimum_gs=None, minimum_ilvl=None, required=()):
        if minimum_gs is None and minimum_ilvl is None and not required:
            raise InvalidInput("Specify at least one requirement")
        records = self.character(name, realm, ["snapshot","progression"] if required else ["snapshot"])
        snapshot = records[0]
        if not snapshot["data"]:
            return records
        awards = records[-1] if required else None
        return dict(character=snapshot["data"]["character"], source=snapshot["source"],
                    sourceUpdatedAt=snapshot["sourceUpdatedAt"],
                    progressionUpdatedAt=awards["sourceUpdatedAt"] if required else None,
                    issues=[issue for r in records for issue in r["issues"]],
                    **analysis.readiness(snapshot["data"], awards and awards["data"],
                                         minimum_gs, minimum_ilvl, required))

    def reference(self, kind):
        if kind not in REFERENCES:
            raise InvalidInput("Unknown reference")
        def load(pages):
            data = json.loads(self._fetch(RAIDING, kind))
            expected = str if kind == "enchants" else dict
            if not isinstance(data, dict) or not data or not all(
                    k.isdigit() and isinstance(v, expected) for k, v in data.items()):
                raise ValueError("Invalid dictionary")
            return data
        return [self._read("reference." + kind, {}, "raiding", load)]

    def site(self, page, *filters):
        """Fetch one public page or a single board selection."""
        if page in BOARDS:
            fields = BOARDS[page]
            if filters and len(filters) != len(fields) and not (page == "pveladder" and len(filters) < 3):
                raise InvalidInput("Expected filters in order: " + ", ".join(fields))
            path = page + ("/season" if page == "prestige" and filters else "")
            path += "".join("/" + segment(v) for v in filters)
            requested = dict(zip(fields, filters))
            record = self._read("armory.board", {"path": path}, "armory",
                                lambda p: p.board(path, **requested))
            if record["data"]:
                record["key"]["selected"] = record["data"]["selected"]
            return [record]
        if page not in PAGES or filters:
            raise InvalidInput("Unknown page or unexpected filters")
        key = {"name": page} if page in ("terms", "privacy") else {}
        def load(p):
            if page == "population":
                return p.population(p.get())
            if page in ("news", "devlog"):
                return p.articles(p.get("" if page == "news" else page))
            if page == "statistics":
                return p.information()
            if page in ("terms", "privacy"):
                return p.policy(page)
            if page == "changelog":
                entries = p.changelog(selected_only=True)
                if not entries:
                    raise ValueError("Missing changelog selector")
                return entries
            return getattr(p, page)()
        record = self._read(PAGES[page], key, "forum" if page == "forum" else "warmane", load)
        if page == "statistics" and record["data"]:
            return [dict(record, key={"realm": row["realm"]}, data=row) for row in record["data"]]
        if page == "changelog" and record["data"]:
            expansion, entries = next(iter(record["data"].items()))
            record["key"] = {"expansion": expansion}
            record["data"] = entries[0] if entries else []
            if entries:
                record["key"]["id"] = entries[0]["id"]
        return [record]


def show(value):
    if value is None:
        return "unknown"
    return "".join(c if c.isprintable() else "?" for c in str(value))


def _roster(record):
    data = record["data"]
    if data:
        print(f"{show(data['name'])} ({show(data['realm'])})  {show(data['faction'])}  "
              f"{len(data['members'])}/{data['member_count']} members  {show(data['pve_points'])} PvE points")
        print("Guild Master:", show(data["guild_master"]))
        print("  ".join(f"{show(rank)} {count}" for rank, count in data["rank_counts"].items()))
        rows = [["Name", "Level", "Race", "Class", "Rank", "Faction", "Achievements", "Professions"]]
        for member in data["members"]:
            jobs = member["professions"]
            rows.append([show(member[k]) for k in ("name", "level", "race", "character_class", "rank",
                                                   "faction", "achievement_points")]
                        + [show(", ".join(jobs) or "-" if jobs is not None else None)])
        widths = [max(map(len, column)) for column in zip(*rows)]
        for row in rows:
            print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())
    for issue in record["issues"]:
        print(show(issue), file=sys.stderr)
    return int(record["status"] != "ok")


def _profile(record, show_gear, talents):
    def describe(kind, code, name, stats=None):
        display = f"{show(name)} ({code})" if name else f"{kind} {code}"
        if stats and stats != name:
            display += f"  |  {show(stats)}"
        return display

    if record["data"] is None:
        print(record["status"], file=sys.stderr)
    else:
        try:
            player = _character(record["data"], record["issues"], record["source"])
        except (ValueError, TypeError, AttributeError, KeyError, IndexError, OverflowError):
            print(ErrorCode.YSERA.message("Invalid character snapshot"), file=sys.stderr)
            return 1
        print(f"{show(player.name)} ({show(player.realm)})")
        print(f"Level {show(player.level)}  {show(player.race)}  {show(player.character_class)}")
        print(f"Guild {show(player.guild)}  GearScore {show(player.gearscore)}  Item level {show(player.average_item_level)}")
        print(f"Source {player.source}  Updated {show(player.updated_at)}")
        if player.source == "armory":
            for label, totals in (player.raw.get("specializations") or {}).items():
                print(f"Specialization {show(label)}  {show(totals)}")
        if not player.talents:
            unknown = "Talent ranks unknown" if player.source == "armory" else "Builds unknown"
            print(unknown if player.talents is None else "No builds listed")
        for key, build in (player.talents or {}).items():
            print(f"{show(key)}  {show(build.name)}  {build.points} points")
            if talents:
                print(f"  Talent string {show(build.talent_string)}")
        if show_gear:
            if not player.equipment:
                print("Equipment unknown" if player.equipment is None else "No equipment listed")
            for item in player.equipment or ():
                print(f"Slot {item.index}  {describe('Item', item.item_id, item.item_name)}")
                if item.enchant_id:
                    bonus = gear.label("enchantStats", item.enchant_id)
                    print(f"  Enchant  {describe('ID', item.enchant_id, item.enchant_name, bonus)}")
                for socket, (code, name) in enumerate(zip(item.gem_ids, item.gem_names), 1):
                    if code:
                        print(f"  Gem {socket}    {describe('ID', code, name, gear.label('gemStats', code))}")
    for issue in record["issues"]:
        print(show(issue), file=sys.stderr)
    return int(record["status"] != "ok")


def _lookup(client, name, realm, args):
    segment(name)
    segment(realm)
    if args["history"] or args["compare"] is not None:
        if any(args[k] for k in ("gear", "talents", "stats", "progression", "pvp", "logs", "track", "all")):
            raise ValueError("History and comparison cannot be combined with profile options")
        if args["history"]:
            return client.history(name, realm)
        return client.compare(name, realm, args["compare"], realm)

    sections = []
    spec = args["logs"]
    if args["all"]:
        sections = list(SECTIONS)
    else:
        if args["stats"]:
            sections.append("stats")
        if args["progression"]:
            sections.append("progression")
        if (args["gear"] or args["talents"] or args["track"] or spec == "auto"
                or not (sections or args["pvp"] or spec)):
            sections.insert(0, "snapshot")
    records = client.character(name, realm, sections, track=args["track"]) if sections else []
    profile = records[0] if records and records[0]["resource"] == "character.snapshot" else None
    armory = profile if profile and profile["source"] == "armory" else None
    if armory and armory["data"]:
        for option, field, code in (("gear", "items", ErrorCode.MAGNI), ("talents", "talents", ErrorCode.MALFURION)):
            if (args[option] or args["all"]) and armory["data"].get(field) is None:
                armory["status"] = "partial"
                armory["issues"].append(code.message())
    if (args["gear"] or args["all"]) and records[0]["data"]:
        rows = records[0]["data"].get("items")
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get("itemId"):
                    row.update(gear.labels(row, include_stats=True))
    if args["pvp"] or args["all"]:
        if armory:
            # Reuse this page even when its cache policy forbids storage.
            pvp = dict(armory, resource="character.pvp")
            if armory["data"]:
                summary = armory["data"]["pvp"]
                pvp.update(data=summary, status="ok" if summary else "partial",
                           issues=[] if summary else [ErrorCode.REXXAR.message()])
            records.append(pvp)
        else:
            records.extend(client.pvp(name, realm))
    if spec or args["all"]:
        if spec in (None, "auto"):
            rank = next((r["data"] for r in records if r["resource"] == "performance.summary"), {})
            spec = str(rank.get("specId"))
        if spec in ("1", "2", "3"):
            records.extend(client.uwu(name, realm, spec))
        else:
            records.append(dict(resource="performance.encounter", key=dict(name=name, realm=realm),
                                source="uwu", status="unavailable", evidence=None, data=None,
                                observedAt=None, sourceUpdatedAt=None,
                                issues=[ErrorCode.VASHJ.message("No UwU spec reported. Supply --logs 1, 2 or 3.")]))
    return records


def _serve():
    try:
        import uvicorn
        from warmane_tools.api import app
    except ImportError:
        print(ErrorCode.MIMIRON.message(), file=sys.stderr)
        return 1
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        if not message.startswith("["):
            message = ErrorCode.KHADGAR.message(message)
        super().error(message)


def main():
    parser = _Parser(description=__doc__,
        epilog="Quick lookup: %(prog)s NAME [REALM] [OPTIONS]. See %(prog)s lookup --help for all flags.")
    parser.add_argument("--version", action="version", version=f"warmane {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    errors = commands.add_parser("errors", help="Explain an error code or list all codes offline")
    errors.add_argument("code", nargs="?", type=str.upper, metavar="NAME")
    quick = commands.add_parser("lookup", help="Look up a name or HTTPS Armory profile URL")
    quick.add_argument("name")
    quick.add_argument("realm", nargs="?", help=f"Default: {DEFAULT_REALM}")
    quick.add_argument("--gear", action="store_true", help="Show gear names, IDs and gem and enchant bonuses")
    quick.add_argument("--talents", action="store_true", help="Show talent strings")
    quick.add_argument("--json", action="store_true", help="Print full JSON instead of a readable profile")
    quick.add_argument("--stats", action="store_true", help="Character statistics")
    quick.add_argument("--achievements", "--progression", dest="progression", action="store_true",
                       help="Raid progression and achievement coverage")
    quick.add_argument("--logs", nargs="?", const="auto", choices=("1", "2", "3", "auto"),
                       help="UwU encounter summaries, using the reported spec by default")
    quick.add_argument("--pvp", action="store_true", help="Public Armory PvP summary")
    quick.add_argument("--all", action="store_true", help="All character sections, PvP and UwU logs")
    quick.add_argument("--track", action="store_true", help="Save snapshot and any selected progression locally")
    mode = quick.add_mutually_exclusive_group()
    mode.add_argument("--history", action="store_true", help="Read local tracking history")
    mode.add_argument("--compare", metavar="OTHER", help="Compare another character on this realm")
    quick.add_argument("--export", type=Path, metavar="FILE", help="Save JSON to a new file")
    commands.add_parser("population", help="Full realm population records")
    commands.add_parser("online", help="Total players online")
    commands.add_parser("realms", help="Realm names and online counts")
    cache = commands.add_parser("cache", help="Inspect or clear cached responses")
    cache.add_argument("action", choices=("info", "clear"))
    commands.add_parser("serve", help="Start the optional API on localhost")
    char = commands.add_parser("character")
    char.add_argument("name")
    char.add_argument("realm")
    char.add_argument("--track", action="store_true", help="Save public snapshot and progression locally")
    char.add_argument("--sections", nargs="+", choices=SECTIONS, default=["snapshot"])
    commands.add_parser("reference").add_argument("kind", choices=REFERENCES)
    for action in ("roster", "guild"):
        sub = commands.add_parser(action, help="Public Armory roster" if action == "roster"
                                  else "Locally tracked guild members, or --roster for public data")
        sub.add_argument("guild")
        sub.add_argument("realm", nargs="?", default=DEFAULT_REALM)
        sub.add_argument("--json", action="store_true", help="Print the full JSON result")
        if action == "guild":
            sub.add_argument("--roster", action="store_true", help="Read the public Armory roster")
    for command in ("history", "uwu", "compare", "analyze", "readiness"):
        sub = commands.add_parser(command)
        sub.add_argument("name")
        sub.add_argument("realm")
        if command == "uwu":
            sub.add_argument("spec", choices=["1","2","3"])
        elif command == "compare":
            sub.add_argument("other")
            sub.add_argument("other_realm")
        elif command == "analyze":
            sub.add_argument("--resolve", action="store_true")
            sub.set_defaults(include_stats=True)
        elif command == "readiness":
            sub.add_argument("--minimum-gs", type=int)
            sub.add_argument("--minimum-ilvl", type=float)
            sub.add_argument("--required", type=int, nargs="+", default=[])
    saved = commands.add_parser("inspect")
    saved.add_argument("kind", choices=["talents", "guild", "lockouts"])
    saved.add_argument("file", type=Path)
    site = commands.add_parser("site")
    site.add_argument("page", choices=[*PAGES, *BOARDS])
    site.add_argument("filters", nargs="*")
    argv = sys.argv[1:]
    if argv and not argv[0].startswith("-") and argv[0] not in commands.choices:
        argv.insert(0, "lookup")
    args = vars(parser.parse_args(argv))
    command = args.pop("command")
    if command == "errors":
        code = args["code"]
        if code and code not in ErrorCode.__members__:
            parser.error("Unknown error code. Run warmane errors to list all codes.")
        for entry in ([ErrorCode[code]] if code else ErrorCode):
            print(entry.message())
        return 0
    if command == "serve":
        return _serve()
    try:
        if command == "lookup":
            name, realm = args["name"], args["realm"]
            if "/" in name or ":" in name:
                match = re.fullmatch(r"https://armory[.]warmane[.]com/character/([^/?#]+)/([^/?#]+)/profile/?", name)
                if not match or realm is not None:
                    parser.error("Expected a single HTTPS Warmane Armory profile URL")
                name, realm = match.groups()
            target = args["export"]
            if target and target.exists():
                parser.error(ErrorCode.GAZLOWE.message())
            with Warmane() as client:
                records = _lookup(client, name, DEFAULT_REALM if realm is None else realm, args)
            if target:
                with target.open("x", encoding="utf8") as output:
                    json.dump(records, output, allow_nan=False, indent=2)
                    output.write("\n")
            if not any(args[k] for k in ("json", "all", "stats", "progression", "pvp", "logs",
                                          "compare", "history")):
                return _profile(records[0], args["gear"], args["talents"])
        elif command == "inspect":
            reader = {"talents":analysis.armory_talents, "guild":analysis.guild_profile,
                      "lockouts":analysis.lockouts}[args["kind"]]
            records = {"data": reader(args["file"].read_text(encoding="utf-8-sig"))}
        else:
            with Warmane() as client:
                if command in ("guild", "roster"):
                    as_json = args.pop("json")
                    if command == "roster" or args.pop("roster"):
                        records = client.roster(**args)
                        if not as_json:
                            return _roster(records[0])
                    else:
                        records = client.guild(**args)
                elif command == "cache":
                    records = (client.store.cache_info() if args["action"] == "info"
                               else {"cleared": client.store.clear_cache()})
                elif command in ("population", "online", "realms"):
                    records = client.site("population")
                    if command != "population" and records[0]["status"] == "ok":
                        data = records[0]["data"]
                        records = {"online": data["total"]} if command == "online" else {"realms": data["realms"]}
                elif command == "site":
                    records = client.site(args["page"], *args["filters"])
                else:
                    records = getattr(client, command)(**args)
    except ValueError as exc:
        if command == "inspect":
            parser.error(ErrorCode.BRANN.message(str(exc)))
        parser.error(str(exc))
    except WarmaneError as exc:
        print(exc, file=sys.stderr)
        return 1
    except FileExistsError:
        print(ErrorCode.GAZLOWE.message(), file=sys.stderr)
        return 1
    except (sqlite3.Error, OSError) as exc:
        code = ErrorCode.BOLVAR if isinstance(exc, sqlite3.Error) else ErrorCode.HEMET
        print(code.message(), file=sys.stderr)
        return 1
    print(json.dumps(records, allow_nan=False))
    if isinstance(records, list):
        return int(any(r["status"] != "ok" for r in records))
    return int(bool(records.get("issues")))
