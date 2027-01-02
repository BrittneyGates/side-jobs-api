# side-jobs-api

A Flask backend API for freelancers and workers juggling multiple side jobs. Tracks client name, job title, pay amount, due date, and status (`scheduled`, `in_progress`, `completed`, `paid`).

## Setup

- Clone the repository and move into the `side-jobs-api` folder
- Create and activate a virtual environment (`.venv`)
- Install dependencies from `requirements.txt` (`pip install -r requirements.txt`)
- Copy `.env.example` to `.env` and fill in your local values
- Start the Flask app

## Environment variables

Copy `.env.example` to `.env` and set these locally (never commit `.env`):

- `SECRET_KEY` — Flask's core secret key for sessions and security
- `JWT_SECRET_KEY` — Secret key used to sign and verify JWT tokens
- `DATABASE_URL` — Database connection URI (falls back to `sqlite:///dev.db` in local development; uses Postgres when running with Docker Compose)
- `POSTGRES_USER` — Postgres username for the `db` container
- `POSTGRES_PASSWORD` — Postgres password for the `db` container
- `POSTGRES_DB` — Postgres database name for the `db` container

## Run with Docker Compose

1. **Clone the repo**

   ```bash
   git clone <repo-url>
   cd side-jobs-api
   ```

2. **Set up env files**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and replace every `CHANGE_ME` value with real local secrets (`SECRET_KEY`, `JWT_SECRET_KEY`, `POSTGRES_PASSWORD`, and matching password in `DATABASE_URL`). Keep `@db:5432` as the host inside Compose. Never commit `.env`.

3. **Start with Compose**

   ```bash
   docker compose up --build -d
   ```

4. **Run migrations**

   ```bash
   docker compose exec web flask --app side_jobs_api:create_app db upgrade
   ```

5. **Verify the app**

   ```bash
   curl http://localhost:8000/health
   ```

   Expected response: `{"status": "ok"}`.

To stop the stack while keeping Postgres data in the named `pgdata` volume:

```bash
docker compose down
```

## Migrations

Use Flask-Migrate (Alembic) to apply schema migrations:

- In Docker Compose: `docker compose exec web flask --app side_jobs_api:create_app db upgrade`
- Locally (SQLite fallback in `instance/`): `flask --app side_jobs_api:create_app db upgrade`

## Production deployment notes (Docker → Render → Neon)

This API is deployed at `https://side-jobs-api.onrender.com` from the `unit-2-user-model` branch (tagged `v1.0`):

1. **Containerization (Docker):** Built a `python:3.12-slim` image running Gunicorn (`side_jobs_api:create_app()`) bound to `0.0.0.0:${PORT:-8000}` with `psycopg[binary]` for Postgres connectivity. Verified locally against Postgres 16 via Docker Compose before deploying (including persistence across `docker compose down` and `up`).
2. **Database (Neon):** Created a managed Postgres database in Neon and configured `DATABASE_URL` using the `postgresql+psycopg://` scheme with `?sslmode=require` (dropping `&channel_binding=require`). Rotated any credentials exposed during setup and kept all secrets strictly in environment variables, never in Git.
3. **Hosting (Render):** Connected a Render Web Service using the `Dockerfile` (blank Docker Command so the image's own `CMD` runs) with `DATABASE_URL`, `SECRET_KEY`, and `JWT_SECRET_KEY` set in Render's environment.
4. **Debugging the first deploy via logs:** On the first deploy, `GET /health` returned `200 OK` (`{"status": "ok"}`), while `POST /auth/register` and `POST /auth/login` returned `500 Internal Server Error`. Because `/health` doesn't query the database, Render Logs were needed to pinpoint the cause: `UndefinedTable: relation "users" does not exist` — the app and DB connection worked, but migrations hadn't been run on Neon yet.
5. **Running migrations & verifying parity:** Applied migrations against Neon with `flask --app side_jobs_api:create_app db upgrade`, then re-ran `POST /auth/register` (`201`), `POST /auth/login` (`200`), and an authenticated `POST /jobs` (`201` with `client_name`, `job_title`, `pay_amount`, `due_date`, `status: "scheduled"`) against both local Docker Compose and Render to confirm identical schemas and behavior.
6. **Handling stale serverless connections:** Enabled `SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}` in `side_jobs_api/config.py` so SQLAlchemy verifies pooled Neon connections before executing queries (helping prevent `psycopg.OperationalError` after idle periods or cold starts).
