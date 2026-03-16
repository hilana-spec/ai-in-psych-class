from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional

from app.db import transaction
from app.models import (
    NoteListItem,
    Project,
    ProjectCreate,
    ResearchNote,
    ResearchNoteCreate,
    ResearchNoteUpdate,
    Tag,
)


def _normalize_tag(name: str) -> str:
    return " ".join(name.lower().strip().split())


class DuplicateProjectNameError(ValueError):
    """Raised when a project name already exists."""


class Repository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def list_projects(self) -> List[Project]:
        rows = self.conn.execute(
            "SELECT id, name, description, created_at, updated_at FROM projects ORDER BY name"
        ).fetchall()
        return [Project.model_validate(dict(row)) for row in rows]

    def create_project(self, payload: ProjectCreate) -> Project:
        cleaned_name = payload.name.strip()
        existing = self.conn.execute(
            "SELECT id FROM projects WHERE lower(name) = lower(?)",
            (cleaned_name,),
        ).fetchone()
        if existing is not None:
            raise DuplicateProjectNameError("A project with this name already exists.")
        with transaction(self.conn):
            cursor = self.conn.execute(
                """
                INSERT INTO projects(name, description)
                VALUES (?, ?)
                """,
                (cleaned_name, payload.description.strip()),
            )
            project_id = cursor.lastrowid
        return self.get_project(project_id)

    def get_project(self, project_id: int) -> Project:
        row = self.conn.execute(
            "SELECT id, name, description, created_at, updated_at FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
        if row is None:
            raise KeyError(f"Project {project_id} not found")
        return Project.model_validate(dict(row))

    def list_tags(self) -> List[str]:
        rows = self.conn.execute("SELECT name FROM tags ORDER BY normalized_name").fetchall()
        return [row["name"] for row in rows]

    def list_notes(
        self,
        project_id: Optional[int] = None,
        tag: Optional[str] = None,
        study_design: Optional[str] = None,
        sort: str = "updated_desc",
    ) -> List[NoteListItem]:
        order_map = {
            "updated_desc": "n.pinned DESC, n.updated_at DESC",
            "updated_asc": "n.pinned DESC, n.updated_at ASC",
            "title_asc": "n.pinned DESC, n.title COLLATE NOCASE ASC",
            "year_desc": "n.pinned DESC, n.publication_year DESC, n.updated_at DESC",
            "year_asc": "n.pinned DESC, n.publication_year ASC, n.updated_at DESC",
        }
        order_clause = order_map.get(sort, order_map["updated_desc"])
        params: List[Any] = []
        where: List[str] = []
        join = ""
        if project_id is not None:
            where.append("n.project_id = ?")
            params.append(project_id)
        if tag:
            join += " JOIN note_tags ntf ON ntf.note_id = n.id JOIN tags tf ON tf.id = ntf.tag_id "
            where.append("tf.normalized_name = ?")
            params.append(_normalize_tag(tag))
        if study_design:
            where.append("n.study_design = ?")
            params.append(study_design)
        where_clause = f"WHERE {' AND '.join(where)}" if where else ""
        rows = self.conn.execute(
            f"""
            SELECT
                n.id,
                n.title,
                n.pinned,
                n.project_id,
                p.name AS project_name,
                n.study_design,
                n.publication_year,
                n.updated_at
            FROM notes n
            LEFT JOIN projects p ON p.id = n.project_id
            {join}
            {where_clause}
            GROUP BY n.id
            ORDER BY {order_clause}
            """,
            params,
        ).fetchall()
        items = []
        for row in rows:
            items.append(
                NoteListItem(
                    **dict(row),
                    tags=self.get_note_tag_names(row["id"]),
                )
            )
        return items

    def create_note(self, payload: ResearchNoteCreate) -> ResearchNote:
        with transaction(self.conn):
            cursor = self.conn.execute(
                """
                INSERT INTO notes(
                    project_id, title, pinned, plain_notes, authors, publication_year, journal, doi,
                    citation, study_design, methods, findings, limitations, body,
                    attached_text, ai_summary
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.project_id,
                    payload.title.strip(),
                    int(payload.pinned),
                    payload.plain_notes.strip(),
                    payload.authors.strip(),
                    payload.publication_year,
                    payload.journal.strip(),
                    payload.doi.strip(),
                    payload.citation.strip(),
                    payload.study_design.strip(),
                    payload.methods.strip(),
                    payload.findings.strip(),
                    payload.limitations.strip(),
                    payload.body.strip(),
                    payload.attached_text.strip(),
                    payload.ai_summary.strip(),
                ),
            )
            note_id = cursor.lastrowid
            self.set_note_tags(note_id, payload.tags)
        return self.get_note(note_id)

    def get_note(self, note_id: int) -> ResearchNote:
        row = self.conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if row is None:
            raise KeyError(f"Note {note_id} not found")
        tags = self.get_note_tags(note_id)
        return ResearchNote.model_validate({**dict(row), "tags": [tag.model_dump() for tag in tags]})

    def update_note(self, note_id: int, payload: ResearchNoteUpdate) -> ResearchNote:
        current = self.get_note(note_id)
        update_data = payload.model_dump(exclude_unset=True)
        merged = current.model_dump()
        merged.update({k: v for k, v in update_data.items() if k != "tags"})
        with transaction(self.conn):
            self.conn.execute(
                """
                UPDATE notes
                SET
                    project_id = ?, title = ?, pinned = ?, plain_notes = ?, authors = ?, publication_year = ?, journal = ?,
                    doi = ?, citation = ?, study_design = ?, methods = ?, findings = ?,
                    limitations = ?, body = ?, attached_text = ?, ai_summary = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    merged["project_id"],
                    merged["title"].strip(),
                    int(bool(merged["pinned"])),
                    merged["plain_notes"].strip(),
                    merged["authors"].strip(),
                    merged["publication_year"],
                    merged["journal"].strip(),
                    merged["doi"].strip(),
                    merged["citation"].strip(),
                    merged["study_design"].strip(),
                    merged["methods"].strip(),
                    merged["findings"].strip(),
                    merged["limitations"].strip(),
                    merged["body"].strip(),
                    merged["attached_text"].strip(),
                    merged["ai_summary"].strip(),
                    note_id,
                ),
            )
            if "tags" in update_data and update_data["tags"] is not None:
                self.set_note_tags(note_id, update_data["tags"])
        return self.get_note(note_id)

    def delete_note(self, note_id: int) -> None:
        with transaction(self.conn):
            deleted = self.conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            if deleted.rowcount == 0:
                raise KeyError(f"Note {note_id} not found")

    def set_note_pinned(self, note_id: int, pinned: bool) -> ResearchNote:
        with transaction(self.conn):
            updated = self.conn.execute(
                """
                UPDATE notes
                SET pinned = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (int(pinned), note_id),
            )
            if updated.rowcount == 0:
                raise KeyError(f"Note {note_id} not found")
        return self.get_note(note_id)

    def set_note_tags(self, note_id: int, tag_names: List[str]) -> None:
        normalized_pairs = []
        for raw_name in tag_names:
            normalized = _normalize_tag(raw_name)
            if normalized:
                normalized_pairs.append((raw_name.strip(), normalized))
        unique_pairs = {normalized: name for name, normalized in normalized_pairs}
        self.conn.execute("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
        for normalized, display_name in unique_pairs.items():
            self.conn.execute(
                """
                INSERT INTO tags(name, normalized_name)
                VALUES (?, ?)
                ON CONFLICT(normalized_name) DO UPDATE SET name = excluded.name
                """,
                (display_name, normalized),
            )
            tag_id = self.conn.execute(
                "SELECT id FROM tags WHERE normalized_name = ?",
                (normalized,),
            ).fetchone()["id"]
            self.conn.execute(
                "INSERT OR IGNORE INTO note_tags(note_id, tag_id) VALUES (?, ?)",
                (note_id, tag_id),
            )

    def get_note_tags(self, note_id: int) -> List[Tag]:
        rows = self.conn.execute(
            """
            SELECT t.id, t.name, t.normalized_name
            FROM tags t
            JOIN note_tags nt ON nt.tag_id = t.id
            WHERE nt.note_id = ?
            ORDER BY t.normalized_name
            """,
            (note_id,),
        ).fetchall()
        return [Tag.model_validate(dict(row)) for row in rows]

    def get_note_tag_names(self, note_id: int) -> List[str]:
        return [tag.name for tag in self.get_note_tags(note_id)]

    def store_ai_summary(self, note_id: int, summary: str) -> None:
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE notes SET ai_summary = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (summary.strip(), note_id),
            )

    def search_notes(self, query: str, project_id: Optional[int] = None, limit: int = 5) -> List[Dict[str, Any]]:
        cleaned_query = " ".join(query.strip().split())
        if not cleaned_query:
            return []
        sql = """
            SELECT
                n.id,
                n.title,
                n.project_id,
                n.plain_notes,
                n.body,
                n.findings,
                n.limitations,
                n.attached_text,
                bm25(notes_fts) AS score
            FROM notes_fts
            JOIN notes n ON n.id = notes_fts.rowid
        """
        params: List[Any] = [cleaned_query]
        where = "WHERE notes_fts MATCH ?"
        if project_id is not None:
            where += " AND n.project_id = ?"
            params.append(project_id)
        sql += f" {where} ORDER BY score LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def store_qa_history(
        self,
        question: str,
        answer: str,
        used_note_ids: List[int],
        project_id: Optional[int],
    ) -> None:
        with transaction(self.conn):
            self.conn.execute(
                """
                INSERT INTO qa_history(question, answer, project_id, used_note_ids)
                VALUES (?, ?, ?, ?)
                """,
                (question, answer, project_id, json.dumps(used_note_ids)),
            )
