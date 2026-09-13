# Resume Evidence API

A local, single-user backend that compares skills mentioned in a job description with supplied project evidence. Each matched skill links back to its source text. Missing skills stay visible so the output can guide learning and resume review.

Built September 2026 as a new portfolio prototype with AI-assisted implementation. It is not past employment experience.

## What it does

- FastAPI endpoints and Pydantic request validation with OpenAPI documentation.
- SQLite persistence with parameterized SQL and transaction cleanup.
- Celery analysis tasks: eager execution for local development, Redis-backed workers through Docker Compose.
- Immutable evidence snapshots for each analysis, durable queued/running/completed/failed status, and failure reporting.
- Boundary-aware skill aliases, source-linked matches, and explicit missing skills.
- Pytest coverage for API workflows, snapshots, SQL input handling, invalid input, and dispatch failure.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install '.[test]'
pytest -q
uvicorn evidence_api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. Tasks run synchronously through Celery eager mode by default.

```bash
curl -X POST http://127.0.0.1:8000/evidence \
  -H 'Content-Type: application/json' \
  -d '{"source":"demo/api.py","text":"Built a Python FastAPI API using SQLite."}'
curl -X POST http://127.0.0.1:8000/matches \
  -H 'Content-Type: application/json' \
  -d '{"job_description":"Python, FastAPI and PostgreSQL experience"}'
```

Fetch the returned `status_url`. Python and FastAPI have evidence; PostgreSQL is a gap.

## Background worker mode

```bash
docker compose up --build
```

API and worker share a SQLite volume; Redis is not exposed on the host. The API binds only to localhost. Docker Compose is supplied as a deployment example; see VALIDATION.md for what was actually executed.

## Limits

The coverage number is **keyword coverage within a small catalog**, not a commercial ATS score, suitability ranking, or hiring probability. It cannot verify authorship, proficiency, years of experience, or whether a skill mention is negated or optional. Source text remains user-authored. This prototype does not generate invented experience or submit applications.

There is no authentication or multi-user isolation. Keep it local and use fictional sample data for demonstrations. SQLite and task snapshots suit small workloads; large-scale operation would need access control, a production database, an outbox for reliable dispatch, worker recovery, observability, and retention controls. A crash between queueing and dispatch may leave a queued record. No production-scale claims are made.

## References

- [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Celery configuration and eager mode](https://docs.celeryq.dev/en/stable/userguide/configuration.html#task-always-eager)

