from repository import TaskRepository


class TaskInputError(ValueError):
    pass


class TaskService:
    def __init__(self, repository: TaskRepository):
        self.repository = repository

    def get_all_tasks(self):
        return self.repository.get_all()

    def get_task(self, task_id: int):
        return self.repository.get_by_id(task_id)

    def create_task(self, title: str):
        if not title.strip():
            raise TaskInputError("title must not be empty")
        return self.repository.create(title)

    def update_task(self, task_id: int, title: str | None, done: bool | None):
        if title is None and done is None:
            raise TaskInputError("Provide title or done")
        if title is not None and not title.strip():
            raise TaskInputError("title must not be empty")
        return self.repository.update(task_id, title, done)

    def delete_task(self, task_id: int):
        return self.repository.delete(task_id)
