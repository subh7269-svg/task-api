import time
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from database import get_connection
from postgres_repository import PostgresTaskRepository
from service import TaskInputError, TaskService

service = TaskService(PostgresTaskRepository())


@asynccontextmanager
async def lifespan(app: FastAPI):
    for attempt in range(30):
        try:
            with get_connection() as conn:
                conn.execute("SELECT 1")
            break
        except psycopg.OperationalError:
            if attempt == 29:
                raise
            time.sleep(1)
    yield


app = FastAPI(title="Task API", version="1.0", lifespan=lifespan)


class TaskCreate(BaseModel):
    title: str


class TaskUpdate(BaseModel):
    title: str | None = None
    done: bool | None = None


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"error": "Invalid request body"})


@app.exception_handler(psycopg.Error)
async def database_error_handler(request: Request, exc: psycopg.Error):
    return JSONResponse(status_code=503, content={"error": "Database temporarily unavailable"})


@app.get("/", description="Get information about the Task API")
def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/health", description="Check whether the API is running")
def health():
    return {"status": "ok"}


@app.get("/tasks", description="Get all tasks")
def get_tasks():
    return service.get_all_tasks()


@app.get("/tasks/{id}", description="Get a task by ID")
def get_task(id: int):
    task = service.get_task(id)
    if task is None:
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    return task


@app.post("/tasks", status_code=201, description="Create a new task")
def create_new_task(task: TaskCreate):
    try:
        return service.create_task(task.title)
    except TaskInputError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})


@app.put("/tasks/{id}", description="Update a task")
def update_existing_task(id: int, task_update: TaskUpdate):
    try:
        updated = service.update_task(id, task_update.title, task_update.done)
    except TaskInputError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})
    if updated is None:
        return JSONResponse(status_code=404, content={"error": f"Task {id} not found"})
    return updated


@app.delete("/tasks/{id}", status_code=204, description="Delete a task")
def delete_existing_task(id: int):
    if not service.delete_task(id):
        return JSONResponse(status_code=404, content={"error": f"Task {id} not found"})
    return None
