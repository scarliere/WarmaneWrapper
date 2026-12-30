"""Lazy, offline WotLK equipment labels. Provider identifiers remain authoritative."""
import gzip
import json
from functools import lru_cache
from importlib.resources import files


@lru_cache(maxsize=1)
def _catalog() -> dict[str, dict[str, str]]:
    blob = files("warmane_tools").joinpath("gear.json.gz").read_bytes()
    return json.loads(gzip.decompress(blob))


def label(kind: str, code: int | None) -> str | None:
    if type(code) is not int or code <= 0:
        return None
    return _catalog()[kind].get(str(code))


def labels(item, *, include_stats=False):
    result = {
        "itemName": label("items", item.get("itemId")),
        "enchantName": label("enchants", item.get("enchantId")),
        "gemNames": [label("gems", item.get(f"gemId{i}")) for i in (1, 2, 3)],
        "transmogName": label("items", item.get("transmogId")),
    }
    if include_stats:
        result["enchantStats"] = label("enchantStats", item.get("enchantId"))
        result["gemStats"] = [label("gemStats", item.get(f"gemId{i}")) for i in (1, 2, 3)]
    return result
