"""Provider contracts and cache policy shared by both transports."""
import math
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote, unquote, urlsplit

from warmane_tools import analysis
from warmane_tools.errors import ErrorCode, IdentityMismatch, InvalidInput
from warmane_tools.store import retry_seconds

UWU = "https://uwu-logs.xyz/"
RAIDING = "https://armory.raiding.site/api/"
SECTIONS = {"snapshot": "", "stats": "/stats", "progression": "/achievements",
            "gearsets": "/gearsets"}


def segment(value):
    if not isinstance(value, str) or not value.strip() or value in (".", "..") or re.search(r"[/\\%\x00-\x1f]", value):
        raise InvalidInput("Expected a single nonempty path segment")
    return quote(value, safe="")


class Failure(Exception):
    def __init__(self, status, reason, code, retry_after=None):
        self.code = code
        self.status = status
        self.retry_after = retry_after
        super().__init__(reason)


def validate_character(payload, key, section, issues):
    identity = payload["character"]
    if any(identity[k].casefold() != v.casefold() for k, v in key.items()):
        raise IdentityMismatch("Character mismatch")
    if payload.get("updatedAt") is not None and not isinstance(payload["updatedAt"], str):
        raise ValueError("Invalid update time")
    if section == "progression":
        if not all(isinstance(payload[k], bool) for k in ("available", "complete")):
            raise ValueError("Invalid coverage flags")
        if not payload["available"] or not payload["complete"]:
            issues.append(ErrorCode.CHO.message())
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
            issues.append(ErrorCode.UTHER.message())
        if payload.get("uwuLogs") is not None and not isinstance(payload["uwuLogs"], dict):
            payload.pop("uwuLogs")
            issues.append(ErrorCode.VOLJIN.message())


def validate_uwu(data, name, realm):
    if data["name"].casefold() != name.casefold() or data["server"].casefold() != realm.casefold():
        raise IdentityMismatch("Unexpected UwU profile")
    if not isinstance(data["bosses"], dict):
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

    def _failure(self, status, reason, wait):
        if status != "throttled":
            return Failure(status, reason + ". Stop requests to this provider.", ErrorCode.GARROSH)
        host = urlsplit(self.base).hostname
        if reason == "Origin busy":
            message = (f"Another local lookup reserved {host}. No request was sent. "
                       "The reservation may end sooner if that lookup finishes.")
        else:
            message = f"{host} returned HTTP 429 (too many requests)."
            if self.block or self.base in self.blocked:
                message += " This client remains suspended for that provider."
        code = ErrorCode.CHROMIE if reason == "Origin busy" else ErrorCode.NOZDORMU
        if wait <= 0:
            return Failure(status, message, code)
        seconds = math.ceil(wait)
        unit = "second" if seconds == 1 else "seconds"
        action = "Retry in" if reason == "Origin busy" else "Wait at least"
        return Failure(status, f"{message} {action} {seconds} {unit}.", code, seconds)

    def begin(self, timeout=0):
        cached = self.store.cached(self.url)
        if cached:
            self.observed, body = cached
            return body
        if self.base in self.blocked:
            status, reason, until = self.blocked[self.base]
            raise self._failure(status, reason, until - time.time())
        self.token, self.wait = self.store.reserve(self.base, timeout)
        if not self.token:
            raise self._failure(*self.wait)
        return None

    def release(self):
        if self.block:
            self.blocked[self.base] = (*self.block, time.time() + self.delay)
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
            self.block = status, reason
            raise self._failure(status, reason, self.delay)
        if code != 200:
            if code == 404 and base == RAIDING and path.count("/") == 2 and path.startswith("character/"):
                _, name, realm = path.split("/")
                raise Failure("cache_miss", (
                    f"Raiding has no cached profile for {unquote(name)} on {unquote(realm)} (HTTP 404). "
                    "The character may still exist. Check the name and realm on Warmane Armory. "
                    "No retry time is available."
                ), ErrorCode.MAIEV)
            if code == 404:
                error = ErrorCode.VALEERA
            elif 300 <= code < 400:
                error = ErrorCode.WRATHION
            elif 500 <= code < 600:
                error = ErrorCode.DEATHWING
            else:
                error = ErrorCode.SYLVANAS
            raise Failure("unavailable", f"HTTP {code}. {error.value}", error)
        body = response.content
        if b"challenge-platform" in body.lower() and b"Just a moment" in body:
            self.delay = 86400
            self.block = ("denied", "Browser challenge")
            raise self._failure(*self.block, self.delay)
        mime = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if mime != ("application/json" if base in (RAIDING, UWU) else "text/html"):
            raise Failure("invalid", ErrorCode.KALECGOS.value, ErrorCode.KALECGOS)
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
