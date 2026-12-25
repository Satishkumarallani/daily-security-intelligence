"""One shared publication calendar. Serialize transitions, commit before side effects."""

import json
import sqlite3
import ssl
from contextlib import contextmanager
from datetime import UTC, datetime
from urllib.parse import urlsplit

import certifi
import psycopg

from ..intelligence.normalize import Item, fingerprint

DDL = [
    """CREATE TABLE IF NOT EXISTS days (
 mode TEXT NOT NULL, day TEXT NOT NULL, status TEXT NOT NULL, data TEXT NOT NULL,
 PRIMARY KEY(mode,day))""",
    """CREATE TABLE IF NOT EXISTS evidence (
 mode TEXT NOT NULL, day TEXT NOT NULL, digest TEXT NOT NULL, vendor TEXT NOT NULL,
 advisory_id TEXT NOT NULL,cves TEXT NOT NULL,source_url TEXT NOT NULL,canonical_url TEXT NOT NULL, published TEXT NOT NULL,
 processing TEXT NOT NULL, linkedin TEXT NOT NULL,last_published TEXT,
 PRIMARY KEY(mode,day,digest))""",
    """CREATE TABLE IF NOT EXISTS seen (
 identity TEXT PRIMARY KEY, day TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS analysis (
 key_hash TEXT PRIMARY KEY, plan TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS billing (
 logged TEXT NOT NULL, tokens_in INTEGER NOT NULL,tokens_out INTEGER NOT NULL,cost DOUBLE PRECISION NOT NULL)""",
]


def log(event, **fields):
    print(json.dumps({"event": event, **fields}, sort_keys=True), flush=True)


class Store:
    def __init__(self, url):
        self.pg = url.startswith("postgresql://")
        if self.pg:
            opts = {"connect_timeout": 10}
            if urlsplit(url).hostname:
                # Bundled libpq may not share the OS OpenSSL lookup path.
                root = ssl.get_default_verify_paths().cafile or certifi.where()
                opts.update(sslmode="verify-full", sslrootcert=root)
            self.conn = psycopg.connect(url, **opts)
        else:
            self.conn = sqlite3.connect(url, timeout=60)
        with self.transaction():
            for statement in DDL:
                self.execute(statement)

    def close(self):
        self.conn.close()

    def execute(self, sql, args=()):
        return self.conn.execute(sql.replace("?", "%s") if self.pg else sql, args)

    @contextmanager
    def transaction(self):
        try:
            if self.pg:
                self.execute("SELECT pg_advisory_xact_lock(732186411)")
            else:
                self.execute("BEGIN IMMEDIATE")
            yield
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def load(self, mode, day):
        row = self.execute(
            "SELECT data FROM days WHERE mode=? AND day=?", (mode, day)
        ).fetchone()
        return json.loads(row[0]) if row else {"status": "NEW"}

    def save(self, mode, day, s):
        self.execute(
            """INSERT INTO days VALUES(?,?,?,?) ON CONFLICT(mode,day)
            DO UPDATE SET status=excluded.status,data=excluded.data""",
            (mode, day, s["status"], json.dumps(s)),
        )
        for row in s.get("raw", []) if s["status"] == "COLLECTED" else []:
            self.execute(
                """INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(mode,day,digest) DO NOTHING""",
                (
                    mode,
                    day,
                    fingerprint(row),
                    row["vendor"],
                    row["advisory_id"],
                    json.dumps(row["cves"]),
                    row["source_url"],
                    Item.model_validate(row).canonical(),
                    row["published"],
                    "collected",
                    "none",
                    None,
                ),
            )
        for phase in ("items", "used"):
            for row in s.get(phase, []):
                self.execute(
                    """UPDATE evidence SET processing=?,linkedin=?,last_published=?
                    WHERE mode=? AND day=? AND digest=?""",
                    (
                        s["status"] if phase == "used" else "selected",
                        s["status"] if phase == "used" else "none",
                        s.get("confirmed") if phase == "used" else None,
                        mode,
                        day,
                        fingerprint(row),
                    ),
                )

    def reserve(self, items, day):
        for x in items:
            for key in x.keys():
                self.execute("INSERT INTO seen VALUES(?,?)", (fingerprint(key), day))

    def seen(self, items):
        keys = {k for x in items for k in x.keys()}
        hashes = {fingerprint(k): k for k in keys}
        values = list(hashes)
        found = set()
        for i in range(0, len(values), 400):
            group = values[i : i + 400]
            rows = self.execute(
                "SELECT identity FROM seen WHERE identity IN ("
                + ",".join("?" for _ in group)
                + ")",
                group,
            )
            found.update(hashes[r[0]] for r in rows)
        return found

    def cached(self, key):
        row = self.execute(
            "SELECT plan FROM analysis WHERE key_hash=?", (key,)
        ).fetchone()
        return row[0] if row else None

    def remember(self, key, plan):
        self.execute(
            "INSERT INTO analysis VALUES(?,?) ON CONFLICT DO NOTHING", (key, plan)
        )

    def usage(self, key, n, m, cost, plan, threshold):
        self.execute(
            "INSERT INTO billing VALUES(?,?,?,?)",
            (datetime.now(UTC).isoformat(), n, m, cost),
        )
        if plan:
            self.remember(key, plan)
        total = self.execute("SELECT sum(cost) FROM billing").fetchone()[0]
        log(
            "usage",
            input_tokens=n,
            output_tokens=m,
            estimated_usd=round(cost, 6),
            total_usd=round(total, 6),
            alert=total >= threshold,
        )
        if total >= threshold:
            print("::warning::Estimated cumulative OpenAI budget threshold reached.")
