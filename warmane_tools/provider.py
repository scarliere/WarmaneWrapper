"""Provider contracts and cache policy shared by both transports."""
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

from warmane_tools import analysis
from warmane_tools.store import retry_seconds

UWU = "https://uwu-logs.xyz/"
RAIDING = "https://armory.raiding.site/api/"
SECTIONS = {"snapshot": "", "stats": "/stats", "progression": "/achievements",
            "gearsets": "/gearsets"}


def segment(value):
    if not isinstance(value, str) or not value.strip() or value in (".", "..") or re.search(r"[/\\%\x00-\x1f]", value):
        raise ValueError("Expected a single nonempty path segment")
    return quote(value, safe="")


class Failure(Exception):
    def __init__(self, status, reason):
        self.status = status
        super().__init__(reason)


def validate_character(payload, key, section, issues):
    identity = payload["character"]
    if any(identity[k].casefold() != v.casefold() for k, v in key.items()):
        raise ValueError("Character mismatch")
    if payload.get("updatedAt") is not None and not isinstance(payload["updatedAt"], str):
        raise ValueError("Invalid update time")
    if section == "progression":
        if not all(isinstance(payload[k], bool) for k in ("available", "complete")):
            raise ValueError("Invalid coverage flags")
        if not payload["available"] or not payload["complete"]:
            issues.append("Achievement coverage unavailable or incomplete")
        if payload["available"] and not isinstance(payload["groups"], list):
            raise ValueError("Missing groups")
        analysis.progression(payload)
    elif section == "gearsets":
        if not isinstance(payload["gearSets"], list):
            raise ValueError("Missing gear sets")
    elif section == "stats":
        if not isinstance(payload["stats"], dict):
            raise ValueError("Missing stats")
    else:
        if not isinstance(payload.get("items"), list) or not isinstance(payload.get("talents"), dict):
            issues.append("Equipment or talent data incomplete")
        if payload.get("uwuLogs") is not None and not isinstance(payload["uwuLogs"], dict):
            payload.pop("uwuLogs")
            issues.append("Invalid performance summary")


def validate_uwu(data, name, realm):
    if (data["name"].casefold() != name.casefold() or data["server"].casefold() != realm.casefold()
            or not isinstance(data["bosses"], dict)):
        raise ValueError("Unexpected UwU profile")


class Request:
    """One read, with a shared SQLite lease and deferred cache write."""
    def __init__(self, store, base, path, blocked):
        self.store = store
        self.base = base
        self.path = path
        self.url = base + path
        self.blocked = blocked
        self.observed = None
        self.allow_history = True
        self.pending = {}
        self.delay = 10
        self.block = None

    def begin(self, timeout=0):
        cached = self.store.cached(self.url)
        if cached:
            self.observed, body = cached
            return body
        if self.base in self.blocked:
            raise Failure(*self.blocked[self.base])
        self.token, self.wait = self.store.reserve(self.base, timeout)
        if not self.token:
            raise Failure(*self.wait)
        return None

    def release(self):
        if self.block:
            self.blocked[self.base] = self.block
        self.store.release(self.base, self.token, self.delay, *(self.block or (None, None)))

    def accept(self, response):
        base, path, url = self.base, self.path, self.url
        self.observed = datetime.now(timezone.utc).isoformat()
        code = response.status_code
        if code in (401, 403, 429) or response.headers.get("cf-mitigated") == "challenge":
            status = "throttled" if code == 429 else "denied"
            reason = f"Origin suspended after HTTP {code} or challenge"
            self.delay = 86400
            if code == 429:
                self.delay = retry_seconds(response.headers.get("Retry-After"))
                reason += "; Retry-After: " + response.headers.get("Retry-After", "unspecified")
            self.block = status, reason
            raise Failure(status, reason)
        if code != 200:
            miss = code == 404 and base == RAIDING and path.count("/") == 2 and path.startswith("character/")
            raise Failure("cache_miss" if miss else "unavailable", f"HTTP {code}")
        body = response.content
        if b"challenge-platform" in body.lower() and b"Just a moment" in body:
            self.delay = 86400
            self.block = ("denied", "Browser challenge")
            raise Failure(*self.block)
        mime = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if mime != ("application/json" if base in (RAIDING, UWU) else "text/html"):
            raise Failure("invalid", "Unexpected content type")
        directives = {}
        for part in response.headers.get("Cache-Control", "").lower().split(","):
            key, _, value = part.strip().partition("=")
            directives[key.strip()] = value.strip(' "')
        self.allow_history = not {"no-store", "private"} & directives.keys()
        if self.allow_history and "no-cache" not in directives and (
                "max-age" in directives or "Expires" not in response.headers):
            try:
                ttl = min(3600, int(directives.get("max-age", 300)))
                age = int(response.headers.get("Age", 0))
                if response.headers.get("Date"):
                    age = max(age, time.time() - parsedate_to_datetime(response.headers["Date"]).timestamp())
                if ttl > max(0, age):
                    self.pending[url] = (time.time() + ttl - max(0, age), self.observed, body)
            except (ValueError, TypeError, OverflowError):
                pass
        return body
