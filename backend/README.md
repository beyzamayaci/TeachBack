# TeachBack backend

FastAPI modular monolith. Layers: router -> service -> repository -> DB. MySQL 8 in production, SQLite in tests.
The LLM is Claude (Anthropic API), used only through `app/integrations/llm`.

## Run

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp ../.env.example ../.env                                # then edit values
alembic upgrade head                                      # creates the 8 tables
uvicorn app.main:app --reload
```

Docs: http://localhost:8000/docs  -  health: `GET /health`.

## Test

```bash
python -m pytest -q      # no MySQL or API key needed (SQLite + a fake LLM)
```

## Notes
- Set `ANTHROPIC_API_KEY` and `LLM_MODEL` (default `claude-haiku-5-5`; use the exact model name of your key).
- Errors always look like `{"error": {"code", "message", "details"}}`.
- Evidence rules: `not_mentioned` is never `incorrect`; a finding without a real quote from the student becomes `uncertain`.
- Not covered by automated tests: real MySQL and real Claude calls.
