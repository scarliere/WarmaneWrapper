"""Check a final release tag and emit the matching changelog section."""
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def notes(version, changelog, tag=None):
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){2}", version):
        raise ValueError("Expected a final SemVer version")
    if tag is not None and tag != "v" + version:
        raise ValueError("Tag does not match package version")
    sections = re.split(r"^## ", changelog, flags=re.MULTILINE)
    if len(sections) < 2 or sections[1].splitlines()[0] != f"[{version}]":
        raise ValueError("Latest changelog entry must match package version")
    body = sections[1].partition("\n")[2].strip()
    if not body:
        raise ValueError("Missing release notes")
    return body


if __name__ == "__main__":
    version = runpy.run_path(str(ROOT / "warmane_tools/__init__.py"))["__version__"]
    print(notes(version, (ROOT / "CHANGELOG.md").read_text(encoding="utf8"), *sys.argv[1:]))
