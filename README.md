<div align="center">

# Resume Evidence API

### Evidence-Linked Job Skill Matching Backend with Immutable Run Snapshots

**FastAPI • Pydantic v2 • SQLite (WAL Mode) • Celery + Redis Workers • Boundary-Aware Skill Aliasing • Docker Compose • Pytest CI**

[![Tests CI](https://github.com/Pratyush-bit69/resume-evidence-api/actions/workflows/tests.yml/badge.svg)](https://github.com/Pratyush-bit69/resume-evidence-api/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-OpenAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![SQLite WAL](https://img.shields.io/badge/SQLite-WAL_Mode-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Celery + Redis](https://img.shields.io/badge/Celery-Redis_Worker-37814A?style=flat-square&logo=celery&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)

[Overview](#overview) · [Architecture](#architecture) · [API Reference](#api-reference) · [Quickstart](#quickstart) · [Docker Compose](#docker-compose-background-worker-mode) · [Limitations & Honesty](#scope--limitations) · [Validation](VALIDATION.md)

</div>

---

## Overview

**Resume Evidence API** is a clean, deterministic backend service that compares skills requested in a job description against user-supplied project evidence (code snippets, READMEs, architecture notes). Every matched skill links directly back to its exact source record, while unmatched skills remain explicitly surfaced as actionable gaps—making it ideal for resume review and study planning without LLM hallucinations.

> Built in September 2026 as a focused backend portfolio prototype. See [`VALIDATION.md`](VALIDATION.md) for the exact scope of executed verification.

### Key Capabilities

| Capability | Design & Implementation |
| :--- | :--- |
| **Source-Linked Skill Matching** | Boundary-aware regex matching (`evidence_api/matching.py`) supporting aliases (e.g. `ASP.NET` → `.NET`, `C++`, `FastAPI`, `PostgreSQL`) without substring false positives. |
| **Immutable Analysis Snapshots** | Each `POST /matches` call snapshots the current evidence corpus before dispatching, so subsequent evidence edits or deletions never retroactively corrupt historical run results. |
| **Durable Run Lifecycle** | Tracks `queued → running → completed / failed` states with explicit `NULL` results until completion and preserved worker failure diagnostics. |
| **SQLite WAL Persistence** | Parameterized SQL with startup schema initialization (`init_db()`), `PRAGMA journal_mode=WAL`, and `busy_timeout=5000` for safe concurrent API + worker access. |
| **Dual Execution Modes** | Zero-broker Celery eager mode (`TASKS_EAGER=1`) for instant local development & tests, or asynchronous Redis-backed Celery workers via Docker Compose. |

---

## Architecture

```mermaid
flowchart LR
    CLIENT["HTTP Client / OpenAPI Docs"] --> API["FastAPI App<br/>evidence_api/main.py"]
    API -->|"CRUD Evidence &<br/>Create Queued Run"| DB[("SQLite WAL Store<br/>evidence_api/store.py")]
    API -->|"Dispatch Snapshot"| MODE{"Execution Mode"}
    MODE -->|"Local Dev (TASKS_EAGER=1)"| TASK["Celery Task<br/>analyze_match_run"]
    MODE -->|"Docker Compose"| REDIS[("Redis Broker<br/>Healthchecked")]
    REDIS --> WORKER["Celery Worker Container"]
    WORKER --> TASK
    TASK --> MATCH["Skill Matcher<br/>evidence_api/matching.py"]
    MATCH -->|"Store Citations + Gaps"| DB
```

---

## API Reference

Interactive Swagger UI is served automatically at `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Status | Description |
| :--- | :--- | :---: | :--- |
| `GET` | `/health` | `200` | Liveness check confirming API readiness. |
| `POST` | `/evidence` | `201` | Store a new evidence item (`{"source": "...", "text": "..."}`). |
| `GET` | `/evidence` | `200` | List all stored evidence items. |
| `DELETE` | `/evidence/{item_id}` | `204` | Remove an evidence item by ID (`404` if not found). |
| `POST` | `/matches` | `202` | Snapshot current evidence and queue a job-description match run; returns `run_id` and `status_url`. |
| `GET` | `/matches/{run_id}` | `200` | Fetch run status (`queued`, `running`, `completed`, `failed`), source-linked matches, coverage ratio, and missing skills. |

---

## Quickstart

### 1. Clone, Install & Run Tests

```bash
git clone https://github.com/Pratyush-bit69/resume-evidence-api.git
cd resume-evidence-api

python3 -m venv .venv
source .venv/bin/activate
pip install '.[test]'

pytest -v
```

### 2. Start the Local Server

```bash
uvicorn evidence_api.main:app --host 127.0.0.1 --port 8000
```

Tasks run synchronously via Celery eager mode (`TASKS_EAGER=1`) by default—no Redis required locally.

### 3. Example End-to-End Request

```bash
# 1. Add project evidence
curl -X POST http://127.0.0.1:8000/evidence \
  -H 'Content-Type: application/json' \
  -d '{"source":"demo/api.py","text":"Built a Python FastAPI service backed by SQLite."}'

# 2. Submit a job description for matching
curl -X POST http://127.0.0.1:8000/matches \
  -H 'Content-Type: application/json' \
  -d '{"job_description":"Looking for Python, FastAPI, ASP.NET, and PostgreSQL experience."}'

# 3. Poll the returned status_url (e.g. /matches/<run_id>)
# -> Matched: Python, FastAPI (linked to demo/api.py)
# -> Missing: .NET, PostgreSQL
```

---

## Docker Compose (Background Worker Mode)

Run the API, Celery worker, and healthchecked Redis broker together with a shared SQLite volume:

```bash
docker compose up --build
```

- The API binds strictly to `127.0.0.1:8000`.
- Redis is internal to the Compose network (not exposed on host ports) and gated with `condition: service_healthy`.
- See [`VALIDATION.md`](VALIDATION.md) for details on what has been verified in CI vs. container mode.

---

## Project Structure

```text
resume-evidence-api/
├── evidence_api/
│   ├── main.py                # FastAPI routes, Pydantic schemas, startup init_db
│   ├── matching.py            # Boundary-aware skill alias catalog & matcher
│   ├── store.py               # SQLite WAL persistence & run snapshot storage
│   └── tasks.py               # Celery app configuration & match analysis task
├── tests/
│   ├── test_api.py            # End-to-end API, snapshot, SQLi, DELETE & error tests
│   └── test_matching.py       # Skill boundary & alias unit tests (incl. ASP.NET)
├── .github/workflows/tests.yml # Automated pytest CI workflow
├── Dockerfile                 # Container image definition
├── compose.yaml               # Multi-container API + Worker + Redis stack
├── pyproject.toml             # Package & test dependencies
├── VALIDATION.md              # Transparent validation & test record
└── LICENSE                    # MIT License
```

---

## Scope & Limitations

- **Deterministic Catalog Coverage, Not an ATS Score:** The coverage ratio reflects exact alias matching within a small skill catalog—it does not evaluate seniority, years of experience, or negated requirements, and never fabricates experience.
- **Single-User Local Design:** There is no authentication or multi-tenant isolation; keep it bound to localhost and use sample/non-sensitive data.
- **Small-Workload Queueing:** SQLite + direct Celery dispatch fits local/prototype workloads; production scale would add auth, PostgreSQL, a transactional outbox, and worker retry/observability tooling.

---

## License

Released under the [MIT License](LICENSE) © 2026 Pratyush Nandan.
