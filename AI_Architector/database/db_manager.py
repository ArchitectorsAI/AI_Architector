# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from core.paths import DATABASE_DIR

DB_FILE = DATABASE_DIR / "ai_architector.db"
JSON_FIELDS = ("screen_structure", "component_list", "file_paths")


class DatabaseManager:
    """SQLite project storage with non-destructive schema migrations."""

    def __init__(self, db_path: Path | str | None = None):
        self.db_path = Path(db_path) if db_path else DB_FILE
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL DEFAULT '',
                    prompt TEXT NOT NULL DEFAULT '',
                    version TEXT NOT NULL DEFAULT '1.0.0',
                    status TEXT NOT NULL DEFAULT 'completed',
                    proj_type TEXT NOT NULL DEFAULT 'python',
                    code_content TEXT NOT NULL DEFAULT '',
                    path TEXT NOT NULL DEFAULT '',
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            existing = {row[1] for row in connection.execute("PRAGMA table_info(projects)")}
            migrations = {
                "description": "TEXT NOT NULL DEFAULT ''",
                "generation_state": "TEXT NOT NULL DEFAULT 'completed'",
                "screen_structure": "TEXT NOT NULL DEFAULT '{}'",
                "component_list": "TEXT NOT NULL DEFAULT '[]'",
                "file_paths": "TEXT NOT NULL DEFAULT '{}'",
            }
            for column, definition in migrations.items():
                if column not in existing:
                    connection.execute(
                        f"ALTER TABLE projects ADD COLUMN {column} {definition}"
                    )
            # Preserve useful information from the legacy schema when new
            # descriptive columns are added to an existing projects table.
            connection.execute(
                "UPDATE projects SET description = prompt "
                "WHERE description = '' AND prompt IS NOT NULL AND prompt <> ''"
            )
            connection.execute(
                "UPDATE projects SET generation_state = status "
                "WHERE generation_state = '' AND status IS NOT NULL AND status <> ''"
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_projects_type ON projects(proj_type)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_projects_project_id ON projects(project_id)"
            )

    @staticmethod
    def _value(args: tuple, kwargs: dict, name: str, index: int, default: Any = None):
        if name in kwargs:
            return kwargs[name]
        return args[index] if len(args) > index else default

    @staticmethod
    def _json_value(value: Any) -> str:
        if isinstance(value, str):
            return value
        try:
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            return "{}"

    def save_project(self, *args, **kwargs) -> int:
        project_id = self._value(args, kwargs, "project_id", 0, "")
        name = self._value(args, kwargs, "name", 1, "")
        prompt = self._value(args, kwargs, "prompt", 2, "")
        version = self._value(args, kwargs, "version", 3, "1.0.0")
        status = self._value(args, kwargs, "status", 4, "completed")
        proj_type = self._value(args, kwargs, "proj_type", 5, "python")
        code_content = self._value(args, kwargs, "code_content", 6, "")
        path = self._value(args, kwargs, "path", 7, "")

        description = self._value(args, kwargs, "description", 8, prompt)
        generation_state = self._value(args, kwargs, "generation_state", 9, status)
        screen_structure = self._value(args, kwargs, "screen_structure", 10, {})
        component_list = self._value(args, kwargs, "component_list", 11, [])
        file_paths = self._value(args, kwargs, "file_paths", 12, {})

        values = (
            str(project_id or ""),
            str(name or ""),
            str(prompt or ""),
            str(version or "1.0.0"),
            str(status or "completed"),
            str(proj_type or "python"),
            str(code_content or ""),
            str(path or ""),
            str(description or ""),
            str(generation_state or status or "completed"),
            self._json_value(screen_structure),
            self._json_value(component_list),
            self._json_value(file_paths),
        )
        with self._transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO projects (
                    project_id, name, prompt, version, status, proj_type,
                    code_content, path, description, generation_state,
                    screen_structure, component_list, file_paths
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                values,
            )
            return int(cursor.lastrowid)

    def get_projects_by_type(self, proj_type: str) -> list[tuple]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, project_id, name, prompt, created_at, code_content
                FROM projects WHERE proj_type = ? ORDER BY created_at DESC, id DESC
                """,
                (proj_type,),
            ).fetchall()
        return [tuple(row) for row in rows]

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE project_id = ? ORDER BY id DESC LIMIT 1",
                (str(project_id),),
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        for field in JSON_FIELDS:
            try:
                result[field] = json.loads(result.get(field) or ("[]" if field == "component_list" else "{}"))
            except (json.JSONDecodeError, TypeError):
                result[field] = [] if field == "component_list" else {}
        return result

    def add_decision(self, project_id: str, decision: str) -> int:
        with self._transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO decisions (project_id, decision) VALUES (?, ?)",
                (str(project_id), str(decision)),
            )
            return int(cursor.lastrowid)

    def get_decisions(self, project_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, project_id, decision, created_at FROM decisions WHERE project_id = ? ORDER BY id",
                (str(project_id),),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_project(self, project_id_or_db_id) -> int:
        """Delete one project row without removing duplicate project-id siblings."""
        with self._transaction() as connection:
            row = connection.execute(
                """
                SELECT id, project_id FROM projects
                WHERE id = ? OR project_id = ?
                ORDER BY CASE WHEN id = ? THEN 0 ELSE 1 END, id DESC
                LIMIT 1
                """,
                (
                    project_id_or_db_id,
                    str(project_id_or_db_id),
                    project_id_or_db_id,
                ),
            ).fetchone()
            if row is None:
                return 0
            row_id, resolved_project_id = int(row[0]), str(row[1])
            cursor = connection.execute(
                "DELETE FROM projects WHERE id = ?",
                (row_id,),
            )
            connection.execute(
                "DELETE FROM decisions WHERE project_id = ?",
                (resolved_project_id,),
            )
            return int(cursor.rowcount)

    def get_all_projects(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT name, path, created_at FROM projects ORDER BY created_at DESC, id DESC"
            ).fetchall()
        return [dict(row) for row in rows]


db_manager = DatabaseManager()
db = db_manager
