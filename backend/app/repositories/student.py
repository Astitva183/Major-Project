"""Lazy SQLite migrations and owner-scoped account operations."""

import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
from secrets import compare_digest, token_urlsafe

from fastapi import HTTPException

SESSION_SECONDS = 8 * 3600
IDLE_SECONDS = 1800
MIGRATIONS = (
    """
CREATE TABLE students (
 id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE sessions (
 digest TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES students ON DELETE CASCADE,
 csrf TEXT NOT NULL, expires INTEGER NOT NULL, idle_until INTEGER NOT NULL
);
CREATE TABLE throttle (bucket TEXT PRIMARY KEY, until INTEGER NOT NULL, attempts INTEGER NOT NULL);
CREATE TABLE consents (
 owner INTEGER NOT NULL REFERENCES students ON DELETE CASCADE, purpose TEXT NOT NULL,
 granted INTEGER NOT NULL, version TEXT NOT NULL, changed INTEGER NOT NULL,
 PRIMARY KEY(owner,purpose)
);
CREATE TABLE profiles (
 owner INTEGER PRIMARY KEY REFERENCES students ON DELETE CASCADE,
 details TEXT NOT NULL, updated INTEGER NOT NULL
);
CREATE TABLE skills (
 owner INTEGER REFERENCES profiles ON DELETE CASCADE, position INTEGER, name TEXT NOT NULL,
 possession TEXT NOT NULL, proficiency TEXT NOT NULL, PRIMARY KEY(owner,position)
);
CREATE TABLE preferences (
 owner INTEGER PRIMARY KEY REFERENCES profiles ON DELETE CASCADE, details TEXT NOT NULL
);
""",
    """
CREATE TABLE saved (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL REFERENCES students ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('recommendation','roadmap','bookmark')),
 career TEXT NOT NULL, title TEXT NOT NULL, strategy TEXT NOT NULL,
 version TEXT NOT NULL, generation TEXT NOT NULL, payload TEXT NOT NULL, created INTEGER NOT NULL,
 UNIQUE(owner,id)
);
CREATE UNIQUE INDEX bookmark ON saved(owner,career) WHERE kind='bookmark';
CREATE TABLE progress (
 owner INTEGER NOT NULL, item INTEGER NOT NULL, resource TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('not_started','in_progress','completed')),
 milestone INTEGER NOT NULL CHECK(milestone IN (0,1)), updated INTEGER NOT NULL,
 PRIMARY KEY(owner,item,resource),
 FOREIGN KEY(owner,item) REFERENCES saved(owner,id) ON DELETE CASCADE
);
CREATE TABLE feedback (
 owner INTEGER NOT NULL, item INTEGER NOT NULL, target TEXT NOT NULL,
 rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), comment TEXT,
 strategy TEXT NOT NULL, version TEXT NOT NULL, generation TEXT NOT NULL,
 consent_version TEXT NOT NULL, submitted INTEGER NOT NULL,
 PRIMARY KEY(owner,item,target),
 FOREIGN KEY(owner,item) REFERENCES saved(owner,id) ON DELETE CASCADE
);
""",
    """
ALTER TABLE skills ADD COLUMN source TEXT NOT NULL DEFAULT 'self_reported';
ALTER TABLE skills ADD COLUMN canonical_element_id TEXT;
""",
)


def digest(value: str):
    return sha256(value.encode()).hexdigest()


@contextmanager
def transaction(path: Path):
    try:
        with _transaction(path) as db:
            yield db
    except sqlite3.IntegrityError:
        raise
    except (sqlite3.Error, OSError) as exc:
        raise StorageUnavailable from exc


class StorageUnavailable(Exception):
    """The private store could not be opened, migrated or updated."""


@contextmanager
def _transaction(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600))
    except FileExistsError:
        pass
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > len(MIGRATIONS):
            raise sqlite3.DatabaseError("Unknown schema")
        for i, migration in enumerate(MIGRATIONS[version:], version + 1):
            for statement in migration.split(";"):
                if statement.strip():
                    db.execute(statement)
            db.execute(f"PRAGMA user_version={i}")
        yield db


def throttle(path, address):
    now = int(time.time())
    with transaction(path) as db:
        db.execute("DELETE FROM throttle WHERE until<=?", (now,))
        db.execute("DELETE FROM sessions WHERE expires<=? OR idle_until<=?", (now, now))
        count = db.execute(
            """INSERT INTO throttle VALUES(?,?,1)
            ON CONFLICT(bucket) DO UPDATE SET attempts=attempts+1 RETURNING attempts""",
            (digest(f"{now // 60}:{address}"), (now // 60 + 1) * 60),
        ).fetchone()[0]
    if count > 12:
        raise HTTPException(
            429, "Too many attempts. Wait one minute.", headers={"Retry-After": "60"}
        )


def issue(db, owner, old):
    now = int(time.time())
    token = token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE digest=?", (digest(old),))
    db.execute(
        "INSERT INTO sessions VALUES(?,?,?,?,?)",
        (digest(token), owner, token_urlsafe(32), now + SESSION_SECONDS, now + IDLE_SECONDS),
    )
    return token


def authenticate(db, token, csrf):
    now = int(time.time())
    row = db.execute(
        """SELECT sessions.*,students.username FROM sessions
        JOIN students ON students.id=owner WHERE digest=? AND expires>? AND idle_until>?""",
        (digest(token), now, now),
    ).fetchone()
    if not row:
        raise HTTPException(401, "Please sign in again.")
    if csrf is not None and not compare_digest(row["csrf"].encode(), csrf.encode()):
        raise HTTPException(403, "Session changed. Reload before continuing.")
    db.execute(
        "UPDATE sessions SET idle_until=? WHERE digest=?", (now + IDLE_SECONDS, row["digest"])
    )
    return Student(db, row["owner"]), row


class Student:
    def __init__(self, db, owner):
        self.db = db
        self.owner = owner

    def execute(self, sql, *values):
        return self.db.execute(sql, (self.owner, *values))

    def consent(self, purpose, enabled):
        self.execute(
            """INSERT INTO consents VALUES(?,?,?,'v1',?)
            ON CONFLICT(owner,purpose) DO UPDATE SET granted=excluded.granted,
            changed=excluded.changed, version=excluded.version""",
            purpose,
            enabled,
            int(time.time()),
        )
        if not enabled:
            if purpose == "storage":
                self.execute("DELETE FROM profiles WHERE owner=?")
                self.execute("DELETE FROM saved WHERE owner=?")
            self.execute("DELETE FROM feedback WHERE owner=?")

    def enabled(self):
        return bool(
            self.execute("""SELECT 1 FROM consents WHERE owner=? AND purpose='storage'
                                  AND granted=1 AND version='v1'""").fetchone()
        )

    def save_profile(self, profile):
        data = profile.model_dump(mode="json")
        skills = data.pop("skills")
        preferences = data.pop("preferences")
        self.execute("DELETE FROM profiles WHERE owner=?")
        self.execute("INSERT INTO profiles VALUES(?,?,?)", json.dumps(data), int(time.time()))
        self.execute("INSERT INTO preferences VALUES(?,?)", json.dumps(preferences))
        for pos, skill in enumerate(skills):
            self.execute(
                "INSERT INTO skills VALUES(?,?,?,?,?,?,?)",
                pos,
                skill["name"],
                skill["possession"],
                skill["proficiency"],
                skill["source"],
                skill.get("canonical_element_id"),
            )

    def profile(self):
        row = self.execute("SELECT details FROM profiles WHERE owner=?").fetchone()
        if not row:
            return None
        data = json.loads(row[0])
        data["preferences"] = json.loads(
            self.execute("SELECT details FROM preferences WHERE owner=?").fetchone()[0]
        )
        data["skills"] = [
            {k: v for k, v in dict(r).items() if v is not None}
            for r in self.execute(
                "SELECT name,possession,proficiency,source,canonical_element_id "
                "FROM skills WHERE owner=? ORDER BY position"
            )
        ]
        return data

    def save(self, kind, code, title, strategy, version, generation, payload):
        if (
            kind == "bookmark"
            and self.execute(
                "SELECT 1 FROM saved WHERE owner=? AND career=? AND kind='bookmark'", code
            ).fetchone()
        ):
            return
        item = self.execute(
            """INSERT INTO saved
            (owner,kind,career,title,strategy,version,generation,payload,created)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            kind,
            code,
            title,
            strategy,
            version,
            generation,
            json.dumps(payload),
            int(time.time()),
        ).lastrowid
        if kind == "roadmap":
            for step in payload["steps"]:
                self.execute(
                    "INSERT INTO progress VALUES(?,?,?,'not_started',0,?)",
                    item,
                    step["resource"]["id"],
                    int(time.time()),
                )

    def item(self, key):
        row = self.execute("SELECT * FROM saved WHERE owner=? AND id=?", key).fetchone()
        if not row:
            raise HTTPException(404, "Saved item not found.")
        return row

    def items(self):
        items = []
        for row in self.execute("SELECT * FROM saved WHERE owner=? ORDER BY id DESC"):
            item = dict(row)
            del item["owner"]
            item["payload"] = json.loads(row["payload"])
            progress = [
                dict(r)
                for r in self.execute(
                    "SELECT resource,state,milestone FROM progress WHERE owner=? AND item=?",
                    row["id"],
                )
            ]
            item["progress"] = progress
            item["completed"] = sum(p["state"] == "completed" for p in progress)
            item["ratings"] = {
                r["target"]: r["rating"]
                for r in self.execute(
                    "SELECT target,rating FROM feedback WHERE owner=? AND item=?", row["id"]
                )
            }
            items.append(item)
        return items

    def update_progress(self, change):
        self.item(change.item)
        cur = self.db.execute(
            """UPDATE progress SET state=?,milestone=?,updated=?
            WHERE owner=? AND item=? AND resource=?""",
            (
                change.state,
                change.milestone,
                int(time.time()),
                self.owner,
                change.item,
                change.resource,
            ),
        )
        if not cur.rowcount:
            raise HTTPException(404, "Activity not found.")
