import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DB_PATH = Path(os.environ.get("SYLVA_DB") or DATA_DIR / "sylva.db")
SESSION_TTL = 7 * 24 * 60 * 60

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    password_hash TEXT NOT NULL, bio TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL, description TEXT NOT NULL, level TEXT NOT NULL,
    category TEXT NOT NULL, is_public INTEGER NOT NULL DEFAULT 0,
    generation_mode TEXT NOT NULL DEFAULT 'manual',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    position INTEGER NOT NULL, title TEXT NOT NULL, content TEXT NOT NULL,
    UNIQUE(course_id, position)
);
CREATE TABLE IF NOT EXISTS progress (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chapter_id INTEGER NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    PRIMARY KEY(user_id, chapter_id)
);
CREATE TABLE IF NOT EXISTS generations (
    id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL, total INTEGER NOT NULL, completed INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'running', message TEXT NOT NULL,
    course_id INTEGER REFERENCES courses(id) ON DELETE CASCADE,
    updated_at INTEGER NOT NULL DEFAULT (CAST(strftime('%s','now') AS INTEGER))
);
CREATE UNIQUE INDEX IF NOT EXISTS generation_active ON generations(owner_id) WHERE status='running';
-- Legacy courses use INTEGER PRIMARY KEY, which may reuse the most recently deleted ID.
CREATE TABLE IF NOT EXISTS course_sequence (singleton INTEGER PRIMARY KEY CHECK(singleton=1), last_id INTEGER NOT NULL);
INSERT OR IGNORE INTO course_sequence SELECT 1, COALESCE(MAX(id),0) FROM courses;
CREATE INDEX IF NOT EXISTS courses_public_idx ON courses(is_public, id);
CREATE INDEX IF NOT EXISTS courses_owner_idx ON courses(owner_id, id);
"""

@contextmanager
def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return f"{salt}:{digest.hex()}"

def verify_password(password: str, stored: str) -> bool:
    salt, _ = stored.split(":", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return hmac.compare_digest(stored, f"{salt}:{digest.hex()}")

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def new_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    conn.execute("INSERT INTO sessions VALUES (?, ?, ?)", (token_hash(token), user_id, now + SESSION_TTL))
    return token

def write_course(conn, owner_id, title, description, level, category, chapters, mode, public=False):
    conn.execute("UPDATE course_sequence SET last_id=max(last_id, (SELECT COALESCE(MAX(id),0) FROM courses))+1")
    course_id = conn.execute("SELECT last_id FROM course_sequence").fetchone()[0]
    conn.execute(
        """INSERT INTO courses (id,owner_id,title,description,level,category,is_public,generation_mode)
           VALUES (?,?,?,?,?,?,?,?)""",
        (course_id, owner_id, title, description, level, category, int(public), mode),
    )
    conn.executemany(
        "INSERT INTO chapters(course_id,position,title,content) VALUES (?,?,?,?)",
        [(course_id, i, ch["title"], ch["content"]) for i, ch in enumerate(chapters, 1)],
    )
    return course_id

def initialize():
    from .seed import seed
    with db() as conn:
        conn.executescript(SCHEMA)
        if os.environ.get("SYLVA_SEED_DEMO", "true").lower() == "true":
            seed(conn)
