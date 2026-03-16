from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0,
    plain_notes TEXT NOT NULL DEFAULT '',
    authors TEXT NOT NULL DEFAULT '',
    publication_year INTEGER,
    journal TEXT NOT NULL DEFAULT '',
    doi TEXT NOT NULL DEFAULT '',
    citation TEXT NOT NULL DEFAULT '',
    study_design TEXT NOT NULL DEFAULT '',
    methods TEXT NOT NULL DEFAULT '',
    findings TEXT NOT NULL DEFAULT '',
    limitations TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    attached_text TEXT NOT NULL DEFAULT '',
    ai_summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    normalized_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS note_tags (
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (note_id, tag_id)
);

CREATE TABLE IF NOT EXISTS qa_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL,
    used_note_ids TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
    title,
    plain_notes,
    body,
    findings,
    limitations,
    attached_text,
    content='notes',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_fts(rowid, title, plain_notes, body, findings, limitations, attached_text)
    VALUES (new.id, new.title, new.plain_notes, new.body, new.findings, new.limitations, new.attached_text);
END;

CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, plain_notes, body, findings, limitations, attached_text)
    VALUES ('delete', old.id, old.title, old.plain_notes, old.body, old.findings, old.limitations, old.attached_text);
END;

CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, plain_notes, body, findings, limitations, attached_text)
    VALUES ('delete', old.id, old.title, old.plain_notes, old.body, old.findings, old.limitations, old.attached_text);
    INSERT INTO notes_fts(rowid, title, plain_notes, body, findings, limitations, attached_text)
    VALUES (new.id, new.title, new.plain_notes, new.body, new.findings, new.limitations, new.attached_text);
END;
"""


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    _migrate_notes_table(conn)
    _rebuild_fts(conn)
    conn.commit()


def _migrate_notes_table(conn: sqlite3.Connection) -> None:
    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(notes)").fetchall()
    }
    if "plain_notes" not in columns:
        conn.execute("ALTER TABLE notes ADD COLUMN plain_notes TEXT NOT NULL DEFAULT ''")
    if "pinned" not in columns:
        conn.execute("ALTER TABLE notes ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")


def _rebuild_fts(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TRIGGER IF EXISTS notes_ai;
        DROP TRIGGER IF EXISTS notes_ad;
        DROP TRIGGER IF EXISTS notes_au;
        DROP TABLE IF EXISTS notes_fts;

        CREATE VIRTUAL TABLE notes_fts USING fts5(
            title,
            plain_notes,
            body,
            findings,
            limitations,
            attached_text,
            content='notes',
            content_rowid='id'
        );

        CREATE TRIGGER notes_ai AFTER INSERT ON notes BEGIN
            INSERT INTO notes_fts(rowid, title, plain_notes, body, findings, limitations, attached_text)
            VALUES (new.id, new.title, new.plain_notes, new.body, new.findings, new.limitations, new.attached_text);
        END;

        CREATE TRIGGER notes_ad AFTER DELETE ON notes BEGIN
            INSERT INTO notes_fts(notes_fts, rowid, title, plain_notes, body, findings, limitations, attached_text)
            VALUES ('delete', old.id, old.title, old.plain_notes, old.body, old.findings, old.limitations, old.attached_text);
        END;

        CREATE TRIGGER notes_au AFTER UPDATE ON notes BEGIN
            INSERT INTO notes_fts(notes_fts, rowid, title, plain_notes, body, findings, limitations, attached_text)
            VALUES ('delete', old.id, old.title, old.plain_notes, old.body, old.findings, old.limitations, old.attached_text);
            INSERT INTO notes_fts(rowid, title, plain_notes, body, findings, limitations, attached_text)
            VALUES (new.id, new.title, new.plain_notes, new.body, new.findings, new.limitations, new.attached_text);
        END;
        """
    )
    conn.execute(
        """
        INSERT INTO notes_fts(rowid, title, plain_notes, body, findings, limitations, attached_text)
        SELECT id, title, plain_notes, body, findings, limitations, attached_text
        FROM notes
        """
    )


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
