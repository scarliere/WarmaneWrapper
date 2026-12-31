"""Pure transformations. Missing data never counts as a failed achievement."""
import re
from collections import Counter
from urllib.parse import parse_qsl, unquote, urlsplit

from bs4 import BeautifulSoup

from warmane_tools import gear
from warmane_tools.errors import IdentityMismatch, InvalidInput


def _check_profile(page, name, realm):
    link = page.select_one('a.active[href$="/profile"]')
    if not link or unquote(urlsplit(link["href"]).path).casefold() != f"/character/{name}/{realm}/profile".casefold():
        raise IdentityMismatch("Unexpected Armory profile")


def _armory_items(profile):
    def item_id(value):
        if value and re.fullmatch(r"[0-9]{1,10}", value):
            return int(value) or None
        return None

    slots = profile.select(".item-model .item-slot")
    if not slots:
        return None
    items = []
    for slot in slots:
        link = slot.select_one("a[rel]")
        if not link:
            if slot.select_one('a[href*="item="], img'):
                return None  # A broken item link is not evidence of an empty slot.
            items.append(None)
            continue
        fields = dict(parse_qsl("&".join(link["rel"])))

        identifier = item_id(fields.get("item"))
        if not identifier:
            return None
        row = dict(itemId=identifier)
        for field, key in (("ench", "enchantId"), ("transmog", "transmogId")):
            if field in fields:
                row[key] = item_id(fields[field])
        for index, gem in enumerate(fields.get("gems", "").split(":")[:3], 1):
            if code := item_id(gem):
                row[f"gemId{index}"] = code
        items.append(row)
    return items if any(items) else None


def armory_snapshot(page, name, realm):
    """Normalize only values displayed on the requested public profile."""
    _check_profile(page, name, realm)
    profile = page.select_one("#character-profile")
    heading = page.select_one(".information-left .name")
    details = page.select_one(".information-left .level-race-class")
    if not profile or not heading or not details:
        raise ValueError("Missing Armory character header")
    displayed = heading.find(string=True, recursive=False)
    match = re.fullmatch(r"Level (\d+) (.+?) (Death Knight|\w+), (.+)",
                         " ".join(details.get_text(" ", strip=True).split()))
    if not match or not displayed:
        raise ValueError("Malformed Armory character header")
    level, race, character_class, server = match.groups()
    if displayed.strip().casefold() != name.casefold() or server.casefold() != realm.casefold():
        raise IdentityMismatch("Armory header mismatch")
    guild = heading.select_one('.guild-name a[href*="/guild/"]')
    points = page.select_one(".information-right .achievement-points")
    score = points.get_text(strip=True).replace(",", "") if points else ""
    identity = {"name": displayed.strip(), "realm": server, "level": int(level),
                "race": race, "class": character_class, "guild": guild.get_text(strip=True) if guild else None,
                "achievementPoints": int(score) if score.isdecimal() else None,
                "gearScore": None, "averageItemLevel": None}

    def labels(section):
        entries = {}
        for value in profile.select(f".{section} .text .value"):
            label = value.find_previous_sibling(string=lambda text: text and text.strip())
            if label and value.get_text(strip=True):
                entries[label.strip()] = " ".join(value.stripped_strings)
        return entries or None

    return dict(character=identity, items=_armory_items(profile), talents=None, updatedAt=None,
                specializations=labels("specialization"), professions=labels("profskills"),
                armoryStats=labels("character-stats"), pvp=labels("pvpbasic"))


def armory_pvp(page, name, realm):
    """Keep the labels and displayed values from the public profile."""
    _check_profile(page, name, realm)
    summary = page.select_one("#character-profile .pvpbasic")
    if summary is None:
        return None
    fields = {}
    for row in summary.select(".text"):
        label = " ".join(s.strip() for s in row.find_all(string=True, recursive=False) if s.strip())
        value = row.select_one(".value")
        if not label or label in fields or value is None or not value.get_text(strip=True):
            raise ValueError("Invalid PvP summary")
        fields[label] = value.get_text(" ", strip=True)
    return fields


def decode_talents(encoded):
    """Return ranks by one-based provider position, preserving zero ranks."""
    if not isinstance(encoded, str) or not re.fullmatch(r"[0-9]{1,512}", encoded):
        raise InvalidInput("Invalid talent string")
    return [{"position": i, "rank": int(rank)} for i, rank in enumerate(encoded, 1)]


def armory_talents(html):
    soup = BeautifulSoup(html, "html.parser")
    active = soup.select_one(".talent-spec-switch .selected[data-spec]")
    builds = []
    for block in soup.select(".talents-container[id^=spec-]"):
        spec = block["id"][5:]
        trees = []
        for frame in block.select(".talent-frame"):
            labels = frame.select(".talent-tree-info span")
            nodes = []
            for tier, row in enumerate(frame.select(".talent-tree .tier"), 1):
                for a in row.select("a.talent"):
                    spell = re.search(r"spell=(\d+)", a.get("href", ""))
                    points = a.select_one(".talent-points")
                    ranks = points and re.fullmatch(r"(\d+)\s*/\s*(\d+)", points.get_text(strip=True))
                    if not spell or not ranks:
                        raise ValueError("Missing talent identifier or rank")
                    rank, maximum = map(int, ranks.groups())
                    if rank > maximum:
                        raise ValueError("Rank exceeds maximum")
                    column = next((int(k[3:]) for k in a.get("class", []) if re.fullmatch(r"col\d+", k)), None)
                    nodes.append(dict(spellId=int(spell[1]), rank=rank, maximum=maximum,
                                      tier=tier, column=column))
            if len(labels) != 2 or not nodes or sum(n["rank"] for n in nodes) != int(labels[1].text):
                raise ValueError("Talent totals do not match")
            trees.append(dict(tree=labels[0].get_text(strip=True), nodes=nodes))
        if not trees:
            raise ValueError("Missing trees")
        builds.append(dict(spec=spec, selected=active["data-spec"] == spec if active else None, trees=trees))
    if not builds:
        raise ValueError("No Armory talent builds")
    return builds


def guild_profile(html, guild=None, realm=None):
    """Read the displayed roster without following any links."""
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one(".information-left .name")
    name = heading.get_text(strip=True) if heading else None
    info = soup.select_one(".information-left .level-faction-realm")
    text = " ".join(info.stripped_strings) if info else ""
    summary = re.search(r"(.+?) Guild,\s*([^,]+),\s*([\d,]+) members?", text, re.I)
    faction, server, total = summary.groups() if summary else (None, None, None)
    count = int(total.replace(",", "")) if total else None
    points = re.search(r"([\d,]+)\s+PVE Points?", text, re.I)
    if guild is not None and ((name or "").casefold() != guild.casefold()
                              or (server or "").casefold() != realm.casefold()):
        raise IdentityMismatch("Unexpected Armory guild")
    members = []
    seen = set()
    body = soup.select_one("#data-table-list")
    table = body.find_parent("table") if body else None
    headers = [h.get_text(" ", strip=True).lower() for h in table.select("thead th")] if table else []

    def number(value):
        raw = (value or "").replace(",", "")
        return int(raw) if raw.isdecimal() else None

    for row in body.select("tr") if body else []:
        link = row.select_one('a[href*="/character/"][href*="/profile"]')
        if not link:
            continue
        path = urlsplit(link["href"]).path.strip("/").split("/")
        if len(path) != 4 or path[0] != "character" or path[-1] != "profile":
            continue
        character, world = map(unquote, path[1:3])
        key = (character.casefold(), world.casefold())
        if not character or key in seen or (server and world.casefold() != server.casefold()):
            continue
        seen.add(key)
        fields = {}
        for header, cell in zip(headers, row.select("td")):
            icons = [img["alt"].strip() for img in cell.select("img[alt]") if img["alt"].strip()]
            value = cell.get_text(" ", strip=True)
            if header == "professions":
                fields[header] = icons or ([value] if value else [])
                if not fields[header] and cell.find("img"):
                    fields[header] = None
            else:
                fields[header] = value or (icons[0] if icons else None)

        members.append(dict(name=character, realm=world, rank=fields.get("rank"),
                            race=fields.get("race"), character_class=fields.get("class"),
                            faction=fields.get("faction"), level=number(fields.get("level")),
                            achievement_points=number(fields.get("achievements points", fields.get("achievement points"))),
                            professions=fields.get("professions")))
    if not members and count != 0:
        raise ValueError("No visible guild member rows")
    ranks = Counter(m["rank"] for m in members if m["rank"])
    master = next((m["name"] for m in members if m["rank"] == "Guild Master"), None)
    return dict(title=soup.title.get_text(strip=True) if soup.title else None,
                name=name, realm=server, faction=faction, member_count=count,
                pve_points=int(points[1].replace(",", "")) if points else None,
                guild_master=master, rank_counts=dict(ranks), members=members,
                complete=len(members) == count if count is not None else None)


def equipment(items, enchants=None, gems=None, *, include_stats=False):
    """Resolve only unambiguous reference IDs. Preserve unclassified enhancements."""
    by_enchant = {}
    for key, gem in (gems or {}).items():
        if gem.get("enchant_id"):
            by_enchant.setdefault(str(gem["enchant_id"]), []).append(key)
    result = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not item.get("itemId"):
            continue
        sockets = []
        for key in ("gemId1", "gemId2", "gemId3"):
            code = item.get(key)
            if not code:
                continue
            ids = set(by_enchant.get(str(code), []))
            if str(code) in (gems or {}):
                ids.add(str(code))
            sockets.append(dict(field=key, code=code, candidates=[
                {"itemId": k, "name": gems[k].get("name")} for k in sorted(ids)]))
        enchant = item.get("enchantId")
        names = gear.labels(item, include_stats=include_stats)
        if enchants and str(enchant) in enchants:
            names["enchantName"] = enchants[str(enchant)]
        result.append(dict(index=index, itemId=item["itemId"], enchantId=enchant,
                           gems=sockets, transmogId=item.get("transmogId"), **names))
    return result


def analyze(snapshot, enchants=None, gems=None, *, include_stats=False):
    builds = {}
    for spec, entry in (snapshot.get("talents") or {}).items():
        if isinstance(entry, dict) and entry.get("talentString"):
            nodes = decode_talents(entry["talentString"])
            builds[spec] = dict(name=entry.get("name"), points=sum(n["rank"] for n in nodes), nodes=nodes)
    items = snapshot.get("items")
    gear_rows = equipment(items, enchants, gems, include_stats=include_stats) if isinstance(items, list) else None
    return dict(builds=builds if isinstance(snapshot.get("talents"), dict) else None, equipment=gear_rows)


def progression(data):
    if not data or data.get("available") is not True:
        return None
    awards = {}
    for group in data.get("groups", []):
        for size in group.get("raidSizes", []):
            for row in size.get("achievements", []):
                if row.get("earned") is True and isinstance(row.get("id"), int):
                    awards[str(row["id"])] = dict(raid=row.get("raid"), size=size.get("raidSize"),
                                                  difficulty=row.get("difficulty"), date=row.get("earnedDate"))
    return dict(complete=data.get("complete") is True, earned=awards)


def compare(left, right):
    """Compare equipped item multisets, independent of the provider's slot order."""
    result = {}
    for field in ("gearScore", "averageItemLevel"):
        a, b = left["character"].get(field), right["character"].get(field)
        result[field] = round(b-a, 3) if all(type(v) in (int, float) for v in (a,b)) else None
    if all(isinstance(s.get("items"), list) for s in (left, right)):
        a, b = (Counter(i["itemId"] for i in s["items"] if isinstance(i, dict) and i.get("itemId"))
                for s in (left, right))
        result.update(added=list((b-a).elements()), removed=list((a-b).elements()))
        def enhancements(snapshot):
            return {item["itemId"]: {k: item[k] for k in ("gemId1", "gemId2", "gemId3", "enchantId")
                                    if k in item} for item in snapshot["items"]
                    if isinstance(item, dict) and item.get("itemId")}
        old, new = enhancements(left), enhancements(right)
        result["enhancements"] = {}
        for item in old.keys() & new.keys():
            if a[item] == b[item] == 1:
                changes = {k: [old[item][k], new[item][k]] for k in old[item].keys() & new[item].keys()
                           if old[item][k] != new[item][k]}
                if changes:
                    result["enhancements"][str(item)] = changes
    if all(isinstance(s.get("talents"), dict) for s in (left, right)):
        result["changedBuilds"] = sorted(k for k in left["talents"].keys() & right["talents"].keys()
                                        if left["talents"][k] != right["talents"][k])
    return result


def readiness(snapshot, awards, minimum_gs=None, minimum_ilvl=None, required=()):
    """Evaluate explicit group requirements with unknowns preserved."""
    checks = []
    for field, threshold in (("gearScore", minimum_gs), ("averageItemLevel", minimum_ilvl)):
        if threshold is not None:
            if not 0 <= threshold < float("inf"):
                raise InvalidInput("Invalid minimum")
            actual = snapshot["character"].get(field)
            passed = actual >= threshold if type(actual) in (int, float) else None
            checks.append(dict(metric=field, minimum=threshold, actual=actual, passed=passed))
    for identifier in dict.fromkeys(required):
        if identifier <= 0:
            raise InvalidInput("Invalid achievement ID")
        matching = [item for group in (awards or {}).get("groups", [])
                    for size in group.get("raidSizes", []) for item in size.get("achievements", [])
                    if item.get("id") == identifier]
        flags = [item.get("earned") for item in matching]
        passed = None
        if awards and awards.get("available") and flags:
            if any(v is True for v in flags):
                passed = True
            elif all(v is False for v in flags):
                passed = False
        checks.append(dict(metric="achievement", id=identifier, passed=passed))
    if not checks:
        raise InvalidInput("Specify a minimum or achievement")
    outcomes = [c["passed"] for c in checks]
    return dict(checks=checks, result="unmet" if False in outcomes else "unknown" if None in outcomes else "met")


def lockouts(export):
    """Parse only the explicit WW1 text format. Never execute saved variables."""
    lines = export.strip().splitlines()
    if not lines or lines[0] != "WW1":
        raise ValueError("Expected WW1 export")
    raids = []
    for line in lines[1:]:
        name, difficulty, size, reset = line.split("\t")
        if not name or not size.isdigit() or not reset.isdigit():
            raise ValueError("Invalid raid row")
        raids.append(dict(name=name, difficulty=difficulty, size=int(size), resetEpoch=int(reset)))
    return raids
