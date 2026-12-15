"""A private directory, one SQLite transaction per operation, forward migrations."""

import os
import sqlite3
from pathlib import Path

from .models import Policy

MIGRATIONS = [
    [
        "CREATE TABLE archive(id TEXT PRIMARY KEY, category TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL, recorded TEXT NOT NULL, dedupe TEXT UNIQUE NOT NULL)",
        "CREATE TABLE memory(id TEXT PRIMARY KEY REFERENCES archive ON DELETE CASCADE, event TEXT, last_day TEXT, confirmed INTEGER DEFAULT 0, updated TEXT NOT NULL)",
        "CREATE INDEX event_idx ON memory(event,last_day)",
        "CREATE TABLE edits(id TEXT REFERENCES archive ON DELETE CASCADE, revision INTEGER, body TEXT, at TEXT, accepted INTEGER DEFAULT 0, PRIMARY KEY(id,revision))",
        "CREATE VIRTUAL TABLE words USING fts5(id UNINDEXED, body, tokenize='trigram')",
    ],
    [
        "CREATE TABLE edges(a TEXT REFERENCES archive ON DELETE CASCADE,b TEXT REFERENCES archive ON DELETE CASCADE,relation TEXT,evidence TEXT,created TEXT,confirmed INTEGER DEFAULT 0, confirmed_at TEXT, PRIMARY KEY(a,b,relation,evidence))",
        "CREATE TABLE progress(seq INTEGER PRIMARY KEY,id TEXT REFERENCES archive ON DELETE CASCADE,body TEXT,at TEXT)",
        "CREATE INDEX progress_by_id ON progress(id,seq)",
        "ALTER TABLE memory ADD COLUMN confirmed_at TEXT",
    ],
    [
        "CREATE TABLE chat_turns(id TEXT PRIMARY KEY REFERENCES archive ON DELETE CASCADE, role TEXT NOT NULL, handoff INTEGER NOT NULL, fingerprint TEXT UNIQUE NOT NULL)",
        "CREATE INDEX chat_handoffs ON chat_turns(handoff,id)",
        "CREATE INDEX edges_by_target ON edges(b)",
    ],
]


def home():
    path = (
        Path(os.environ.get("CHRONICLE_HOME", "~/.local/share/life-chronicle"))
        .expanduser()
        .resolve()
    )
    if any((d / ".git").exists() for d in [path, *path.parents]):
        raise PermissionError("choose a location outside Git")
    return path


def private(path):
    stat = path.lstat()
    if path.is_symlink() or stat.st_uid != os.getuid() or stat.st_mode & 0o077:
        raise PermissionError("require private owner-only paths")


def connect(init=False, *, chat=False):
    root = home()
    db = root / "archive.sqlite3"
    config = root / "policy.json"
    if chat and (not init or root.exists()):
        raise FileExistsError("chat setup requires a fresh directory")
    if init:
        root.mkdir(mode=0o700, parents=True, exist_ok=not chat)
    private(root)
    if init and not config.exists():
        # Never replace missing permissions on an existing archive with broad defaults.
        if db.exists():
            raise PermissionError("restore the policy before migration")
        policy = (
            Policy(read=["chat"], write=["chat"], chat_read=["chat"], chat_write=True)
            if chat
            else Policy()
        )

        with open(config, "x", opener=lambda p, f: os.open(p, f, 0o600)) as out:
            out.write(policy.model_dump_json(indent=2) + "\n")
    private(config)
    policy = Policy.model_validate_json(config.read_bytes())
    if init and not db.exists():
        db.touch(mode=0o600, exist_ok=False)
    private(db)
    conn = sqlite3.connect(db, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA secure_delete=ON")
    conn.execute("PRAGMA temp_store=MEMORY")
    try:
        conn.execute("BEGIN IMMEDIATE" if init else "BEGIN")
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version > len(MIGRATIONS) or (not init and version != len(MIGRATIONS)):
            raise ValueError("schema mismatch")
        for i in range(version, len(MIGRATIONS)):
            for sql in MIGRATIONS[i]:
                conn.execute(sql)
            conn.execute(f"PRAGMA user_version={i + 1}")
        conn.commit()
        return conn, policy
    except Exception:
        conn.close()
        raise
