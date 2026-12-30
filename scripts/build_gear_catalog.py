"""Build offline display labels from a WoWSims checkout and two CLI reference exports."""
import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def reference(path):
    record, = read(path)
    if record["status"] != "ok" or not record["data"]:
        raise ValueError(f"Missing reference data in {path}")
    return record["data"]


# WoWSims proto/common.proto Stat indices. Omit duplicate melee/spell and ranged columns.
GEM_STATS = {
    0: "Strength", 1: "Agility", 2: "Stamina", 3: "Intellect", 4: "Spirit",
    5: "Spell Power", 6: "Mana per 5 sec", 7: "Hit Rating", 8: "Critical Strike Rating",
    9: "Haste Rating", 10: "Spell Penetration", 11: "Attack Power",
    15: "Armor Penetration Rating", 16: "Expertise Rating", 22: "Defense Rating",
    25: "Dodge Rating", 26: "Parry Rating", 27: "Resilience Rating",
    29: "Arcane Resistance", 30: "Fire Resistance", 31: "Frost Resistance",
    32: "Nature Resistance", 33: "Shadow Resistance",
}

# Static stat arrays omit triggered and on-use effects. Summarized from WoWSims spell tooltips.
SPECIAL_EFFECTS = {
    "1900": "Melee chance: heal 75-125 and gain 100 Strength for 15s (reduced above level 60)",
    "2673": "Chance on hit: +120 Agility and increased attack speed",
    "3225": "Chance on hit: +120 Armor Penetration Rating",
    "3238": "+5 Herbalism, Mining and Skinning",
    "3239": "Chance on hit: extra Fire damage",
    "3241": "Chance on melee hit: heal yourself",
    "3251": "Chance against giants: extra damage and a slow",
    "3273": "Chance on damage: extra Frost damage and a slow against targets below level 73",
    "3365": "+4% Parry and 50% shorter disarms",
    "3366": "+2% weapon damage as Fire (4% against undead)",
    "3367": "Deflect 4% spell damage and reduce silence duration by 50%",
    "3368": "Chance on hit: heal 3% and gain 15% Strength for 15s",
    "3369": "Chance on hit: +20% damage on the next two Frost or Shadow attacks",
    "3370": "+2% weapon damage as Frost and increased Frost vulnerability",
    "3594": "+2% Parry and 50% shorter disarms",
    "3595": "Deflect 2% spell damage and reduce silence duration by 50%",
    "3599": "Use: confuse nearby mechanical enemies",
    "3601": "Use: throw a frag bomb (6 min cooldown)",
    "3603": "Use: deal 1654-2020 Fire damage (45s cooldown)",
    "3604": "Use: +340 Haste Rating for 12s (60s cooldown)",
    "3605": "+23 Agility and a 30s parachute on use",
    "3722": "Chance on spellcast: +295 Spell Power for 15s",
    "3728": "Chance on spellcast: restore 400 mana",
    "3730": "Chance on attack: +400 Attack Power for 15s",
    "3731": "+28 Hit Rating and 50% shorter disarms",
    "3789": "Chance on hit: +400 Attack Power and reduced armor",
    "3790": "Chance on harmful spell: +250 Haste Rating",
    "3847": "+25 Defense and +2% Stamina",
    "3849": "+81 Block Value and 50% shorter disarms",
    "3870": "Build up to 5 charges on hits or bleeds. Below 35% health, heal 360-440 per charge",
    "3878": "+45 Stamina and a chance to control an enemy on use",
    "3883": "+13 Defense and +1% Stamina",
}


def gem_bonus(gem, effect):
    if gem["color"] == 1:
        if not effect:
            return None
        for short, full in ((" AP ", " Attack Power "), (" SP ", " Spell Power "),
                            (" Crit ", " Critical Strike Rating "), (" MP5 ", " Mana per 5 sec ")):
            effect = effect.replace(short, full)
        return "When active: " + effect
    stats = gem["stats"]
    return " and ".join(f"+{stats[i]:g} {name}" for i, name in GEM_STATS.items() if stats[i]) or None


def catalog(assets, gems, enchants):
    items = {}
    stones = {}
    bonuses = {}
    effects = defaultdict(set)
    for filename in ("db.json", "leftover_db.json"):
        db = read(assets / "database" / filename)
        for item in db["items"]:
            if item.get("name"):
                items[str(item["id"])] = item["name"]
        for gem in db["gems"]:
            key = str(gem["id"])
            stones[key] = gem["name"]
            effect = gems.get(key, {}).get("enchant_id")
            bonuses[key] = gem_bonus(gem, enchants.get(str(effect)))
        for enchant in db["enchants"]:
            effects[str(enchant["effectId"])].add(enchant["name"])

    # Some effects are shared by several named enchants. Prefer a common effect label then.
    labels = dict(enchants)
    labels.update(read(assets / "enchants" / "descriptions.json"))
    enchant_stats = {k: v for k, v in labels.items() if "+" in v or "%" in v or k == "3748"}
    enchant_stats.update(SPECIAL_EFFECTS)
    for code, names in effects.items():
        if len(names) == 1:
            labels[code] = next(iter(names))

    # The provider also lists gear in its gem dictionary. Trust only known gem items.
    candidates = defaultdict(set)
    for item_id in stones:
        candidates[item_id].add(item_id)
        effect = gems.get(item_id, {}).get("enchant_id")
        if effect:
            candidates[str(effect)].add(item_id)
    unique = {code: next(iter(ids)) for code, ids in candidates.items() if len(ids) == 1}
    return {"items": items, "enchants": labels, "enchantStats": enchant_stats,
            "gems": {code: stones[key] for code, key in unique.items()},
            "gemStats": {code: bonuses[key] for code, key in unique.items() if bonuses[key]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wowsims", type=Path)
    parser.add_argument("gems", type=Path)
    parser.add_argument("enchants", type=Path)
    args = parser.parse_args()
    data = catalog(args.wowsims / "assets", reference(args.gems), reference(args.enchants))
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    target = ROOT / "warmane_tools" / "gear.json.gz"
    target.write_bytes(gzip.compress(encoded, mtime=0))
    (ROOT / "LICENSE-WOWSIMS").write_bytes((args.wowsims / "LICENSE").read_bytes())
    print({key: len(values) for key, values in data.items()})


if __name__ == "__main__":
    main()
