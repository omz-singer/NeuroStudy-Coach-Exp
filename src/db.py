"""
src/db.py
SQLite database layer for NeuroStudy Coach.
Handles assignment CRUD operations.
"""

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional

# Store the DB file in a local `data/` folder next to the project root
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "neurostudy.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist yet."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                course      TEXT    NOT NULL,
                due_date    TEXT    NOT NULL,   -- ISO-8601 string
                est_hours   REAL    NOT NULL,
                priority    TEXT    NOT NULL,   -- Low / Medium / High
                type        TEXT    NOT NULL,   -- Essay / Exam / Project / Lab / Other
                created_at  TEXT    NOT NULL
            )
        """)
        conn.commit()


# ---------- CRUD ----------

def add_assignment(
    name: str,
    course: str,
    due_date: datetime,
    est_hours: float,
    priority: str,
    assignment_type: str,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO assignments (name, course, due_date, est_hours, priority, type, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                course,
                due_date.isoformat(),
                est_hours,
                priority,
                assignment_type,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        return cur.lastrowid


def get_all_assignments() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM assignments ORDER BY due_date ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def update_assignment(
    assignment_id: int,
    name: str,
    course: str,
    due_date: datetime,
    est_hours: float,
    priority: str,
    assignment_type: str,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE assignments
            SET name=?, course=?, due_date=?, est_hours=?, priority=?, type=?
            WHERE id=?
            """,
            (
                name,
                course,
                due_date.isoformat(),
                est_hours,
                priority,
                assignment_type,
                assignment_id,
            ),
        )
        conn.commit()


def delete_assignment(assignment_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM assignments WHERE id=?", (assignment_id,))
        conn.commit()
