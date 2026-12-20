from database import get_connection
from repository import Task, TaskRepository


class PostgresTaskRepository(TaskRepository):
    def get_all(self) -> list[Task]:
        with get_connection() as conn:
            rows = conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()
        return [self._task(row) for row in rows]

    def get_by_id(self, task_id: int) -> Task | None:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT id, title, done FROM tasks WHERE id = %s", (task_id,)
            ).fetchone()
        return self._task(row) if row else None

    def create(self, title: str) -> Task:
        with get_connection() as conn:
            row = conn.execute(
                "INSERT INTO tasks (title, done) VALUES (%s, FALSE) "
                "RETURNING id, title, done",
                (title,),
            ).fetchone()
        return self._task(row)

    def update(self, task_id: int, title: str | None, done: bool | None) -> Task | None:
        with get_connection() as conn:
            row = conn.execute(
                "UPDATE tasks SET title = COALESCE(%s, title), "
                "done = COALESCE(%s, done) WHERE id = %s "
                "RETURNING id, title, done",
                (title, done, task_id),
            ).fetchone()
        return self._task(row) if row else None

    def delete(self, task_id: int) -> bool:
        with get_connection() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
            return cursor.rowcount > 0

    @staticmethod
    def _task(row) -> Task:
        return {"id": row["id"], "title": row["title"], "done": row["done"]}
