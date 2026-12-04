import pytest
from fastapi.testclient import TestClient
from evidence_api.main import app
from evidence_api.tasks import celery

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_DB", str(tmp_path / "test.sqlite3"))
    celery.conf.task_always_eager = True
    with TestClient(app) as c:
        yield c

def test_complete_workflow(client):
    item=client.post("/evidence",json={"source":"demo/api.py","text":"Built a FastAPI Python API with SQLite."})
    assert item.status_code == 201
    r=client.post("/matches",json={"job_description":"Python FastAPI PostgreSQL"})
    assert r.status_code == 202
    result=client.get(r.json()["status_url"]).json()
    assert result["status"] == "completed"
    assert result["result"]["missing_skills"] == ["postgresql"]
    assert result["result"]["evidence"]["python"][0]["id"] == item.json()["id"]

def test_snapshot_survives_new_evidence(client):
    r=client.post("/matches",json={"job_description":"Docker"}).json()
    client.post("/evidence",json={"source":"new", "text":"Docker"})
    assert client.get(r["status_url"]).json()["result"]["missing_skills"] == ["docker"]

def test_sql_injection_is_stored_as_text(client):
    text="'); DROP TABLE evidence; -- Python"
    assert client.post("/evidence",json={"source":"test","text":text}).status_code == 201
    assert client.get("/evidence").json()[0]["text"] == text

@pytest.mark.parametrize("payload", [{"source":" ","text":"Python"},{"source":"demo","text":""},{"source":"demo","text":"x"*40001}])
def test_invalid_input(client,payload):
    assert client.post("/evidence",json=payload).status_code == 422

def test_unknown_run(client):
    assert client.get("/matches/missing").status_code == 404

def test_dispatch_failure(client,monkeypatch):
    from evidence_api.main import analyze
    def fail(*args): raise RuntimeError("broker down")
    monkeypatch.setattr(analyze,"delay",fail)
    response=client.post("/matches",json={"job_description":"Python"})
    assert response.status_code == 503
    run_id=response.json()["detail"]["run_id"]
    run = client.get(f"/matches/{run_id}").json()
    assert run["status"] == "failed"
    assert run["result"]["error"] == "Task dispatch or execution failed."

def test_eager_worker_failure_preserves_worker_error(client, monkeypatch):
    import evidence_api.tasks as tasks_mod
    def boom(*args): raise RuntimeError("worker crash")
    monkeypatch.setattr(tasks_mod, "match", boom)
    response = client.post("/matches", json={"job_description": "Python"})
    assert response.status_code == 503
    run_id = response.json()["detail"]["run_id"]
    run = client.get(f"/matches/{run_id}").json()
    assert run["status"] == "failed"
    assert run["result"]["error"] == "Analysis failed; inspect worker logs."

def test_delete_evidence(client):
    created = client.post("/evidence", json={"source": "demo/api.py", "text": "Python FastAPI"}).json()
    item_id = created["id"]
    assert client.delete(f"/evidence/{item_id}").status_code == 204
    assert client.get("/evidence").json() == []
    assert client.delete(f"/evidence/{item_id}").status_code == 404

def test_update_run_stores_sql_null_for_none(client, tmp_path):
    import sqlite3
    from evidence_api.store import new_run, update_run
    run_id = new_run()
    update_run(run_id, "running")
    con = sqlite3.connect(str(tmp_path / "test.sqlite3"))
    try:
        raw_result = con.execute("SELECT result FROM runs WHERE id=?", (run_id,)).fetchone()[0]
    finally:
        con.close()
    assert raw_result is None

