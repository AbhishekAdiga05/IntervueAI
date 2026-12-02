"""Database repository supporting Neon PostgreSQL (via DATABASE_URL) and local SQLite."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


BACKEND_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(
    os.getenv("INTERVIEW_DB_PATH", BACKEND_DIR / "data" / "intervueai.sqlite3")
)


def _database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip()


def _is_postgres() -> bool:
    url = _database_url()
    return url.startswith("postgresql://") or url.startswith("postgres://")


@contextmanager
def _connect() -> Iterator[tuple[Any, bool]]:
    if _is_postgres():
        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(_database_url(), row_factory=dict_row)
        try:
            yield connection, True
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection, False
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _sql(query: str, is_pg: bool) -> str:
    return query.replace("?", "%s") if is_pg else query


def initialize_database() -> None:
    with _connect() as (connection, is_pg):
        if is_pg:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS interviews (
                    id TEXT PRIMARY KEY,
                    position TEXT NOT NULL,
                    level TEXT NOT NULL,
                    interview_type TEXT NOT NULL,
                    question_count INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'in_progress',
                    created_at TEXT NOT NULL DEFAULT to_char(
                        CURRENT_TIMESTAMP AT TIME ZONE 'UTC',
                        'YYYY-MM-DD HH24:MI:SS'
                    ),
                    overall_score INTEGER,
                    report_json TEXT
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS interview_turns (
                    id SERIAL PRIMARY KEY,
                    interview_id TEXT NOT NULL REFERENCES interviews(id),
                    question_number INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    answer TEXT,
                    feedback_json TEXT,
                    UNIQUE(interview_id, question_number)
                )
                """
            )
        else:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS interviews (
                    id TEXT PRIMARY KEY,
                    position TEXT NOT NULL,
                    level TEXT NOT NULL,
                    interview_type TEXT NOT NULL,
                    question_count INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'in_progress',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    overall_score INTEGER,
                    report_json TEXT
                );
                CREATE TABLE IF NOT EXISTS interview_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    interview_id TEXT NOT NULL REFERENCES interviews(id),
                    question_number INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    answer TEXT,
                    feedback_json TEXT,
                    UNIQUE(interview_id, question_number)
                );
                """
            )


def create_interview(
    interview_id: str,
    position: str,
    level: str,
    interview_type: str,
    question_count: int,
) -> None:
    with _connect() as (connection, is_pg):
        connection.execute(
            _sql(
                "INSERT INTO interviews (id, position, level, interview_type, question_count) "
                "VALUES (?, ?, ?, ?, ?)",
                is_pg,
            ),
            (interview_id, position, level, interview_type, question_count),
        )


def add_question(
    interview_id: str,
    question_number: int,
    question: str,
    evidence: list[dict],
) -> None:
    with _connect() as (connection, is_pg):
        connection.execute(
            _sql(
                "INSERT INTO interview_turns "
                "(interview_id, question_number, question, evidence_json) VALUES (?, ?, ?, ?)",
                is_pg,
            ),
            (interview_id, question_number, question, json.dumps(evidence)),
        )


def save_answer(
    interview_id: str,
    question_number: int,
    answer: str,
    feedback: dict,
) -> None:
    with _connect() as (connection, is_pg):
        connection.execute(
            _sql(
                "UPDATE interview_turns SET answer = ?, feedback_json = ? "
                "WHERE interview_id = ? AND question_number = ?",
                is_pg,
            ),
            (answer, json.dumps(feedback), interview_id, question_number),
        )


def save_report(interview_id: str, report: dict) -> None:
    with _connect() as (connection, is_pg):
        connection.execute(
            _sql(
                "UPDATE interviews SET status = 'completed', overall_score = ?, report_json = ? "
                "WHERE id = ?",
                is_pg,
            ),
            (report["overall_score"], json.dumps(report), interview_id),
        )


def get_interview(interview_id: str) -> dict | None:
    with _connect() as (connection, is_pg):
        interview = connection.execute(
            _sql("SELECT * FROM interviews WHERE id = ?", is_pg), (interview_id,)
        ).fetchone()
        if interview is None:
            return None
        turns = connection.execute(
            _sql(
                "SELECT question_number, question, evidence_json, answer, feedback_json "
                "FROM interview_turns WHERE interview_id = ? ORDER BY question_number",
                is_pg,
            ),
            (interview_id,),
        ).fetchall()

    result = dict(interview)
    result["report"] = json.loads(result.pop("report_json")) if result["report_json"] else None
    result["turns"] = [
        {
            "question_number": turn["question_number"],
            "question": turn["question"],
            "evidence": json.loads(turn["evidence_json"]),
            "answer": turn["answer"],
            "feedback": json.loads(turn["feedback_json"]) if turn["feedback_json"] else None,
        }
        for turn in turns
    ]
    return result


def list_interviews(limit: int = 50) -> list[dict]:
    """Return recent interview summaries with their saved reports."""
    with _connect() as (connection, is_pg):
        order_by = "i.created_at DESC" if is_pg else "i.created_at DESC, i.rowid DESC"
        rows = connection.execute(
            _sql(
                "SELECT i.id, i.position, i.level, i.interview_type, i.question_count, "
                "i.status, i.created_at, i.overall_score, i.report_json, "
                "(SELECT COUNT(*) FROM interview_turns t "
                "WHERE t.interview_id = i.id AND t.answer IS NOT NULL) AS answered_count "
                f"FROM interviews i ORDER BY {order_by} LIMIT ?",
                is_pg,
            ),
            (limit,),
        ).fetchall()

    return [
        {
            "id": row["id"],
            "position": row["position"],
            "level": row["level"],
            "interview_type": row["interview_type"],
            "question_count": row["question_count"],
            "answered_count": row["answered_count"],
            "status": row["status"],
            "created_at": row["created_at"],
            "overall_score": row["overall_score"],
            "report": json.loads(row["report_json"]) if row["report_json"] else None,
        }
        for row in rows
    ]


def delete_interview(interview_id: str) -> bool:
    """Delete an interview and all of its turns. Returns True if found."""
    with _connect() as (connection, is_pg):
        connection.execute(
            _sql("DELETE FROM interview_turns WHERE interview_id = ?", is_pg),
            (interview_id,),
        )
        cursor = connection.execute(
            _sql("DELETE FROM interviews WHERE id = ?", is_pg),
            (interview_id,),
        )
        return (cursor.rowcount or 0) > 0
