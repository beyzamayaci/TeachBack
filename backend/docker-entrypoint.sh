#!/bin/sh
# Apply database migrations, then start the API. If a migration fails the container stops, so a broken schema is never served.
set -e
alembic upgrade head
# Optional demo data (SEED_DEMO_DATA=1). It does nothing if the demo accounts already exist.
if [ "$SEED_DEMO_DATA" = "1" ]; then
  python -m app.seed
fi
# Optional: the team's mock dataset (students, courses, PDFs). Skips students that already exist.
if [ "$SEED_MOCK_DATASET" = "1" ]; then
  python -m app.seed_dataset
fi
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
