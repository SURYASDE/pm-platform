# Project Management Platform

A lightweight Jira/Trello-style app. Users sign up, create projects, invite members and track tasks.
Authorization is a centralised **Policy-Based Access Control (PBAC)** layer. There are no roles anywhere.

## Overview

| Area | What is implemented |
| --- | --- |
| Auth | Register, login, logout, JWT (HS256) with `jti`; logout revokes the token; bcrypt password hashing |
| Projects | Create, list, view, update, delete, add and remove members |
| Tasks | Create, view, update, delete, search, filter by status and priority, paginate |
| Authorization | `authorize(user, action, resource)` backed by `policies.json` (configurable, not hard-coded) |
| Client | React: login, register, dashboard, project list, project details, task details |
| DevOps | Dockerfiles, `docker-compose.yml`, GitHub Actions CI, Alembic migrations |
| Quality | Policy unit tests, API tests, consistent errors, logging, Swagger docs |

## Architecture

```
React (nginx)  ->  /api/v1  ->  FastAPI routers  ->  services  ->  SQLAlchemy  ->  PostgreSQL
                                     |               |
                                     |               +--> authorize(user, action, resource)
                                     +--> JWT auth dependency          (app/authz, policies.json)
```

```
backend/app
  routers/    HTTP only: parse input, call a service, wrap the response
  services/   business logic; calls authorize() before any change
  authz/      the PBAC layer: engine.py, rules.py, policies.json, filters.py
  models.py   SQLAlchemy tables           schemas/   Pydantic request and response models
  core/       config, security (JWT, bcrypt), deps (current user), exceptions, handlers, logging
alembic/      database migrations
tests/        test_policies.py (unit), api/ (end-to-end through the API)
frontend/src  pages/, components/, api.js (all backend calls), auth.jsx (session)
```

### How authorization works

1. A **rule** is a small function that answers one yes/no question, for example `is_project_owner` or `task_is_todo` (`authz/rules.py`).
2. `authz/policies.json` maps each **action** to rules, using `all` (every rule must pass) or `any` (at least one):
   ```json
   "task:delete": { "all": ["task_is_todo", "is_project_owner"], "message": "..." }
   ```
3. `authorize(user, "task:delete", task)` loads the policy, runs the rules and raises `PermissionDenied` (HTTP 403, with the policy's message) if it fails.
4. Services and routers never check who the user is. They only call `authorize`.
5. An action with no policy is **denied** (default deny). An unknown rule name fails at start-up.

| Policy (from the brief) | Action | Rules |
| --- | --- | --- |
| Project visibility | `project:view` | member |
| Project update / delete | `project:update`, `project:delete` | owner |
| Task creation | `task:create` | member |
| Task update | `task:update` | creator **or** assignee |
| Task delete | `task:delete` | status is Todo **and** owner |
| Task completion | `task:complete` | has assignee **and** title, description, priority, due date filled in |

Extra actions (not in the brief): `project:manage_members` (owner), `task:view` (member).

Listing projects cannot call `authorize` per row, so the same "members only" rule is applied inside the SQL query (`authz/filters.py`). A test checks the list and the single-project policy agree.

### Database

```
users(id, email unique, full_name, hashed_password, created_at)
projects(id, name, description, status, owner_id -> users, created_at, updated_at)
project_members(project_id -> projects, user_id -> users, joined_at)   PK (project_id, user_id)
tasks(id, project_id -> projects, title, description, status, priority,
      assignee_id -> users (nullable), creator_id -> users, due_date, created_at, updated_at)
revoked_tokens(jti, expires_at)
```

Constraints: foreign keys with sensible delete behaviour (deleting a project cascades to its members and tasks; deleting an assignee sets `assignee_id` to null), check constraints on status and priority, and composite indexes on `(project_id, status)` and `(project_id, priority)` for the filtered task lists.

## Technology choices

- **FastAPI**: automatic validation, dependency injection for auth, and free Swagger docs.
- **SQLAlchemy 2 + Alembic**: typed models and versioned migrations.
- **PostgreSQL**: the Docker default. Tests use in-memory SQLite.
- **PyJWT + bcrypt**: standard, small libraries.
- **React + Vite**: small client with no UI framework, so every line is readable.

## Run with Docker

```bash
docker compose up --build
```

- App: http://localhost:3000
- API docs (Swagger): http://localhost:8000/docs
- OpenAPI JSON: http://localhost:8000/openapi.json
- Health check: http://localhost:8000/health

The backend container runs `alembic upgrade head` before it starts. Copy `.env.example` to `.env` to change settings.

## Run locally (without Docker)

```bash
# Backend (uses SQLite unless DATABASE_URL is set)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload          # http://localhost:8000

# Client (second terminal)
cd frontend
npm install
npm run dev                            # http://localhost:5173 (proxies /api to :8000)
```

## Tests

```bash
cd backend
python -m pytest -q
```

`tests/test_policies.py` tests every policy with plain objects. `tests/api/` runs the real app against in-memory SQLite and covers auth, logout revocation, each policy end to end, pagination, search, filters and dashboard stats.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./app.db` (compose: Postgres) | SQLAlchemy URL |
| `SECRET_KEY` | `dev-only-change-me` | JWT signing key. **Change in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Allowed browser origins |
| `LOG_LEVEL` | `INFO` | Logging level |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | `pm_user`, `pm_password`, `pm_db` | Database container |

## API summary

All routes are under `/api/v1`. Success: `{"success": true, "data": ..., "meta": ...}`. Errors: `{"success": false, "error": {"code", "message", "details"}}`.

| Method | Path | Notes |
| --- | --- | --- |
| POST | `/auth/register` | 201, 409 if the email exists |
| POST | `/auth/login` | returns `access_token` and the user |
| POST | `/auth/logout` | 204; the token is revoked |
| GET | `/auth/me` | current user |
| GET, POST | `/projects` | list (paginated, `search`), create |
| GET, PATCH, DELETE | `/projects/{id}` | view, update, delete |
| POST | `/projects/{id}/members` | body `{"email"}` |
| DELETE | `/projects/{id}/members/{user_id}` | owner cannot be removed |
| GET, POST | `/projects/{id}/tasks` | list with `search`, `status`, `priority`, `assignee_id`, `page`, `page_size`; create |
| GET, PATCH, DELETE | `/tasks/{id}` | view, update, delete |
| GET | `/dashboard/stats` | totals for the user's projects and tasks |

Status codes used: 200, 201, 204, 400 (business rule), 401 (no or bad token), 403 (policy denied), 404, 409, 422 (validation).

## Assumptions

- The project owner is created as a member automatically and cannot be removed.
- Members are added by the email of an already registered user.
- A task assignee must be a member of the project. Removing a member unassigns their tasks.
- "Required task information" for completion means title, description, priority and due date.
- The completion policy is checked whenever the saved status is Completed, so a completed task cannot lose its assignee.
- "Active projects" on the dashboard means projects with status `active`; "pending tasks" means not completed.
- The project owner is not automatically allowed to edit someone else's task, because the brief limits task updates to the creator and the assignee.

## Trade-offs

- **403 vs 404 for non-members**: the API answers 403 with the policy message. It tells outsiders a project id exists, but gives clearer errors. Switching to 404 is a one-line change in the service layer.
- **Logout storage**: revoked token ids are stored in the database. A Redis set with expiry would be faster, and a cleanup job should delete expired rows.
- **Policy format**: policies are JSON lists of named rules. That is easy to read and change, but conditions beyond what the rules express still need new Python rules. A full policy language (OPA, Cedar) would be more powerful but heavier.
- **Single access token**: no refresh token, to keep the flow simple.
- **List filtering**: the visibility rule exists twice (rule function and SQL filter). A test keeps them in sync.
- **Tokens in localStorage**: simple, but exposed to XSS. HttpOnly cookies would be safer.

## Not implemented (bonus ideas)

Refresh tokens, drag-and-drop board, Redis caching, WebSockets, email notifications, audit log.
