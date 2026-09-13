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
    assert client.get(f"/matches/{run_id}").json()["status"] == "failed"

