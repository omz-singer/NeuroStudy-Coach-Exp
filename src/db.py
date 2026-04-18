"""
src/db.py
SQLite database layer for NeuroStudy Coach.
Handles assignment, blocked day, and study session CRUD operations.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, date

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
                due_date    TEXT    NOT NULL,
                est_hours   REAL    NOT NULL,
                priority    TEXT    NOT NULL,
                type        TEXT    NOT NULL,
                created_at  TEXT    NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS blocked_days (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                day     TEXT    NOT NULL UNIQUE   -- ISO date string e.g. 2026-04-20
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                assignment_id   INTEGER NOT NULL,
                session_date    TEXT    NOT NULL,   -- ISO date string
                duration_mins   INTEGER NOT NULL,
                session_number  INTEGER NOT NULL,
                total_sessions  INTEGER NOT NULL,
                FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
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

# ---------- Blocked Days ----------

def get_blocked_days() -> list[str]:
    with get_connection() as conn:
        rows = conn.execute("SELECT day FROM blocked_days ORDER BY day ASC").fetchall()
    return [r["day"] for r in rows]


def add_blocked_day(day) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO blocked_days (day) VALUES (?)",
            (day.isoformat(),)
        )
        conn.commit()


def remove_blocked_day(day) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM blocked_days WHERE day=?", (day.isoformat(),))
        conn.commit()


# ---------- Study Sessions ----------

def save_study_sessions(sessions: list) -> None:
    """Replace all existing sessions with a freshly generated schedule."""
    with get_connection() as conn:
        conn.execute("DELETE FROM study_sessions")
        conn.executemany(
            """
            INSERT INTO study_sessions
                (assignment_id, session_date, duration_mins, session_number, total_sessions)
            VALUES (:assignment_id, :session_date, :duration_mins, :session_number, :total_sessions)
            """,
            sessions,
        )
        conn.commit()


def get_study_sessions() -> list:
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT ss.*, a.name as assignment_name, a.course, a.priority, a.type
            FROM study_sessions ss
            JOIN assignments a ON ss.assignment_id = a.id
            ORDER BY ss.session_date ASC
        """).fetchall()
    return [dict(r) for r in rows]
