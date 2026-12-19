#!/bin/sh
# Apply database migrations, then start the API. If a migration fails the container stops, so a broken schema is never served.
set -e
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
