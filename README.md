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
- `DATABASE_URL` — Database connection URI (falls back to `sqlite:///dev.db` in development)

## Migrations

Database migrations are not set up yet.
For development, the SQLite database (`dev.db`) is created automatically in the `instance/` folder when the app first runs.
