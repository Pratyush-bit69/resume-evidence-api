# Validation

Executed locally on September 13, 2026 with Python 3.14:

```text
pytest -q tests
14 passed in 1.06s
```

The suite exercises real FastAPI TestClient requests, a temporary SQLite database, and Celery eager tasks. It verifies evidence persistence, input limits, source-linked output, snapshot stability, unknown-run handling, language-token boundaries, and dispatch failure state.

Two dependency deprecation warnings were emitted (Starlette HTTPX integration and an AnyIO alias). They did not fail the tests.

GitHub Actions also completed successfully for the published initial commit using Python 3.12: https://github.com/Pratyush-bit69/resume-evidence-api/actions/runs/34773988557

Docker builds and Redis-backed distributed workers have not yet been executed. Their configuration is included for reproducibility; no deployment or production-performance claim is made.
