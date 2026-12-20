"""Import existing SQLite tasks into PostgreSQL without deleting the source."""
import sqlite3
from pathlib import Path

from database import get_connection


def main():
    source = Path(__file__).resolve().parent / "tasks.db"
    if not source.exists():
        raise SystemExit(f"SQLite source database not found: {source}")

    with sqlite3.connect(source) as sqlite_conn:
        rows = sqlite_conn.execute(
            "SELECT id, title, done FROM tasks ORDER BY id"
        ).fetchall()

    with get_connection() as postgres_conn:
        for task_id, title, done in rows:
            postgres_conn.execute(
                "INSERT INTO tasks (id, title, done) VALUES (%s, %s, %s) "
                "ON CONFLICT (id) DO UPDATE SET title = EXCLUDED.title, done = EXCLUDED.done",
                (task_id, title, bool(done)),
            )
        postgres_conn.execute(
            "SELECT setval(pg_get_serial_sequence('tasks', 'id'), "
            "COALESCE((SELECT MAX(id) FROM tasks), 1), "
            "EXISTS(SELECT 1 FROM tasks))"
        )
    print(f"Imported {len(rows)} SQLite task(s). The SQLite file was left unchanged.")


if __name__ == "__main__":
    main()
