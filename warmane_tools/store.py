"""Shared, local SQLite state. Never store headers or cookies."""
import os
import json
import sqlite3
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from uuid import uuid4


def retry_seconds(value):
    try:
        return max(10, int(value))
    except (ValueError, TypeError):
        try:
            return max(10, parsedate_to_datetime(value).timestamp() - time.time())
        except (TypeError, ValueError, OverflowError, AttributeError):
            return 3600


class Store:
    def __init__(self, path=None):
        if path is None:
            path = os.environ.get("WARMANE_DB") or Path.home() / ".warmane-wrapper" / "state.sqlite3"
        if str(path) != ":memory:":
            Path(path).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=10, check_same_thread=False)
        try:
            self._initialize()
        except sqlite3.Error:
            self.db.close()
            raise

    def _initialize(self):
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS cache(
                url TEXT PRIMARY KEY, expires REAL, observed TEXT, body BLOB);
            CREATE TABLE IF NOT EXISTS limits(
                origin TEXT PRIMARY KEY, until REAL, token TEXT, status TEXT, reason TEXT);
            CREATE TABLE IF NOT EXISTS observations(
                realm TEXT, name TEXT, resource TEXT, observed TEXT, updated TEXT,
                guild TEXT, payload TEXT, PRIMARY KEY(realm,name,resource,observed));
            CREATE INDEX IF NOT EXISTS guild_members ON observations(realm,guild);
        """)

    def cached(self, url):
        return self.db.execute("SELECT observed,body FROM cache WHERE url=? AND expires>?",
                               (url, time.time())).fetchone()

    def cache_info(self):
        count, fresh, size = self.db.execute(
            "SELECT count(*), count(CASE WHEN expires > ? THEN 1 END), coalesce(sum(length(body)),0) FROM cache",
            (time.time(),)).fetchone()
        return dict(entries=count, fresh=fresh, expired=count - fresh, bytes=size)

    def clear_cache(self):
        with self.db:
            return self.db.execute("DELETE FROM cache").rowcount

    def save(self, pending):
        if not pending:
            return
        with self.db:
            self.db.execute("DELETE FROM cache WHERE expires<=?", (time.time(),))
            self.db.executemany("INSERT OR REPLACE INTO cache VALUES (?,?,?,?)",
                                [(url, *entry) for url, entry in pending.items()])
            self.db.execute("DELETE FROM cache WHERE rowid IN (SELECT rowid FROM cache ORDER BY rowid DESC LIMIT -1 OFFSET 128)")

    def reserve(self, origin, timeout=0):
        # An expiring reservation prevents a crashed process from blocking the origin forever.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT until,status,reason FROM limits WHERE origin=?", (origin,)).fetchone()
            now = time.time()
            wait = max(0, row[0] - now) if row else 0
            if wait and row[1]:
                return None, (row[1], row[2], wait)
            token = uuid4().hex
            self.db.execute("INSERT OR REPLACE INTO limits VALUES (?,?,?,?,?)",
                            (origin, now + wait + max(120, timeout + 10), token, "throttled", "Origin busy"))
        return token, wait

    def release(self, origin, token, delay=10, status=None, reason=None):
        with self.db:
            self.db.execute("UPDATE limits SET until=?, status=?, reason=? WHERE origin=? AND token=?",
                            (time.time() + delay, status, reason, origin, token))

    def track(self, record):
        data = record["data"]
        if not data or record["resource"] not in ("character.snapshot", "character.progression"):
            return
        identity = data["character"]
        guild = identity.get("guild")
        if isinstance(guild, dict):
            guild = guild.get("name")
        guild = guild if isinstance(guild, str) else None
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO observations VALUES(?,?,?,?,?,?,?)",
                            (identity["realm"].casefold(), identity["name"].casefold(),
                             record["resource"], record["observedAt"], record["sourceUpdatedAt"],
                             guild, json.dumps(dict(data, source=record['source']), allow_nan=False)))

    def observations(self, name, realm, resource):
        rows = self.db.execute("""SELECT observed,updated,payload FROM observations
            WHERE realm=? AND name=? AND resource=? ORDER BY observed""",
            (realm.casefold(), name.casefold(), resource))
        return [dict(observedAt=t, sourceUpdatedAt=u, data=json.loads(body)) for t,u,body in rows]

    def guild_members(self, guild, realm):
        rows = self.db.execute("""SELECT name,guild FROM observations AS o
            WHERE realm=? AND resource='character.snapshot' AND observed=(
                SELECT MAX(observed) FROM observations
                WHERE realm=o.realm AND name=o.name AND resource=o.resource)""", (realm.casefold(),))
        return [name for name, label in rows if label and label.casefold() == guild.casefold()]
