# Task API

A small FastAPI CRUD service backed by PostgreSQL. Docker Compose starts the API and database together; PostgreSQL data is stored in a named volume.

## Architecture

- **Routes (`main.py`)** accept HTTP requests, preserve the A2 status codes and response shapes, and call the service.
- **Service (`service.py`)** is the application-level boundary for task operations.
- **Repository interface (`repository.py`)** defines the operations storage must provide.
- **PostgreSQL repository (`postgres_repository.py`)** implements those operations with parameterized SQL.
- **Connection setup (`database.py`)** reads `DATABASE_URL` and creates short-lived connections.

The A2 route definitions and schemas were retained. The former SQLite helper module was replaced with connection configuration, while CRUD SQL moved behind the repository.

## Stack and project structure

Python 3.12, FastAPI, Pydantic, Uvicorn, Psycopg 3, PostgreSQL 16, Docker Compose.

```text
main.py                 Routes and request models
service.py              Task application operations
repository.py           Repository contract
postgres_repository.py  PostgreSQL CRUD implementation
database.py             Connection configuration
init.sql                Fresh-volume schema initialization
migrate_sqlite.py       Explicit one-time SQLite data import
Dockerfile              FastAPI image
docker-compose.yml      API, PostgreSQL, health check, named volume
requirements.txt        Python dependencies
.env.example            Local configuration template
```

## Prerequisites and configuration

Install Docker Desktop with Docker Compose enabled. From the project directory, copy `.env.example` to `.env` and adjust the local password if desired. Compose reads `.env`; the application connects to the Compose service hostname `db`.

```powershell
Copy-Item .env.example .env
docker compose up --build
```

The API is available at `http://localhost:8000`; interactive docs are at `/docs`. The `.env` file is ignored by Git. `.env.example` contains placeholder credentials.

## API

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/` | API information |
| GET | `/health` | API process health |
| GET | `/tasks` | List tasks |
| GET | `/tasks/{id}` | Read one task; 404 if absent |
| POST | `/tasks` | Create a task; 201 |
| PUT | `/tasks/{id}` | Update `title`, `done`, or both |
| DELETE | `/tasks/{id}` | Delete a task; 204 |

Examples:

```sh
curl http://localhost:8000/tasks
curl http://localhost:8000/tasks/1
curl -X POST http://localhost:8000/tasks -H "Content-Type: application/json" -d '{"title":"Prepare release"}'
curl -X PUT http://localhost:8000/tasks/1 -H "Content-Type: application/json" -d '{"done":true}'
curl -i -X DELETE http://localhost:8000/tasks/1
curl -i http://localhost:8000/tasks/999999
curl -i -X POST http://localhost:8000/tasks -H "Content-Type: application/json" -d '{"title":42}'
```

An empty title or an update with no fields returns 400. Invalid Pydantic request bodies also return 400, matching the existing handler.

## PostgreSQL initialization and persistence

On a new PostgreSQL data directory, the official image runs `init.sql` from `/docker-entrypoint-initdb.d`. It creates the `tasks` table. Those scripts run only when PostgreSQL initializes an empty data directory. Restarting with an existing named volume does not rerun the scripts; schema changes then need a separate migration.

The `postgres_data` named volume persists database files across container recreation. `docker compose down` removes containers and the network but leaves this volume. `docker compose down -v` also removes named volumes and deletes persisted database data; do not use it for persistence checks.

## Importing the existing A2 SQLite data

The repository audit found five existing rows in `tasks.db`. The file remains in place and is ignored by Git. After starting the stack, import those rows once:

```powershell
docker compose exec app python migrate_sqlite.py
```

The import is parameterized and upserts by task ID, then adjusts PostgreSQL's identity sequence. Run it once against a fresh PostgreSQL volume; running it again will replace matching PostgreSQL rows with the SQLite versions. It never deletes or overwrites `tasks.db`.

## Verification procedure

Run the stack with `docker compose up --build`, then use the curl examples above. Verify all CRUD operations, a nonexistent ID (404), and invalid request validation (400). Database startup is gated by `pg_isready`; the application also retries its initial connection for up to 30 seconds. Runtime database errors return 503.

To genuinely check persistence, create a task and note its ID, then:

```powershell
docker compose down
docker compose up --build
curl http://localhost:8000/tasks/<id>
docker compose restart db
curl http://localhost:8000/tasks/<id>
```

The first read checks after full stack shutdown and recreation; the second checks after a PostgreSQL container restart. Keep the `postgres_data` volume by using `down`, not `down -v`.

## Migration summary

The API routes, request models, response shapes, validation rules, and status codes were retained. The storage module changed from SQLite CRUD functions to connection configuration; a repository contract, service layer, PostgreSQL repository, schema SQL, and explicit SQLite importer were added. Docker, dependency, environment, ignore, and documentation files support the new stack.
