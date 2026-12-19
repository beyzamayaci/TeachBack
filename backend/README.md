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

## Demo data

`python -m app.seed` adds 6 demo students (all `@teachback.dev`, password `Demo12345!`) from the same school and department, with courses, concepts and several days of activity, so the analysis, learning path and community pages are not empty. The jury account is `demo@teachback.dev`. It uses the app's own API with a scripted model, so Claude is not called. Running it twice does nothing; `python -m app.seed --reset` removes only the demo accounts and rebuilds them.

### Team mock dataset (`seed_data/mock_dataset_02`)
`python -m app.seed_dataset` (Docker: `docker compose exec backend python -m app.seed_dataset`, or `SEED_MOCK_DATASET=1` in `.env`) registers the 5 students from `demo_data.json` (password `Demo12345!`, development only), saves their school profile, creates their courses and uploads the 12 lecture PDFs through the real API. With `ANTHROPIC_API_KEY` set it also finds the concepts and submits the dataset's student explanations as TeachBack sessions, then prints the AI's result next to `expected_status`. The expected statuses are only test expectations and are never stored; no evaluation history is invented. Existing students are skipped.

With Docker: `docker compose exec backend python -m app.seed`, or set `SEED_DEMO_DATA=1` in `.env` to seed on every start. The data lives in the database (the `dbdata` volume), not in git, so each new server must run the seed itself.
