# TeachBack backend

FastAPI modular monolith. Layers: router -> service -> repository -> DB. MySQL 8 in production, SQLite in tests.
The LLM is Claude (Anthropic API), used only through `app/integrations/llm`.

## Run

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp ../.env.example ../.env                                # then edit values
alembic upgrade head                                      # creates the tables (8 from the schema file + user_profiles)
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

## Community knowledge

Students give their university and department in the first-sign-up popup (`PUT /api/me/profile`, table `user_profiles`, migration `0002`; it is a ninth table, `documents/teachback_mysql_schema.sql` is unchanged). `GET /api/community` then shows, for students of the same school and department:

- terms that at least half of the assessed students have not got yet, with counts and the caller's own state;
- courses taken by several of them (self-reported past courses and TeachBack courses), with example terms.

Privacy rules (enforced in `modules/community/service.py`, covered by `tests/test_community.py`): only students who share (`share_with_community`) are counted and only they can see the view; nothing is shown for a group, term or course with fewer than `COMMUNITY_MIN_STUDENTS` students (default 3); the response holds counts only, never names, ids or student text. School and department are matched after normalising case, accents and Turkish letters.
