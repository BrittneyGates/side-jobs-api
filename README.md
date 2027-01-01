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
