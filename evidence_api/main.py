from typing import Annotated
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints
from .store import add_evidence, all_evidence, new_run, get_run, update_run
from .tasks import analyze

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40000)]
Source = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]

class EvidenceInput(BaseModel):
    source: Source
    text: Text

class MatchInput(BaseModel):
    job_description: Text

app = FastAPI(title="Resume Evidence API", version="0.1.0", description="Local single-user prototype. Match job skill mentions to supplied evidence. No synthetic experience or hiring predictions.")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/evidence", status_code=201)
def create_evidence(payload: EvidenceInput):
    return add_evidence(payload.source, payload.text)

@app.get("/evidence")
def list_evidence():
    return all_evidence()

@app.post("/matches", status_code=202)
def create_match(payload: MatchInput):
    snapshot = all_evidence()
    run_id = new_run()
    try:
        analyze.delay(run_id, payload.job_description, snapshot)
    except Exception:
        update_run(run_id, "failed", {"error": "Task dispatch or execution failed."})
        raise HTTPException(503, {"run_id": run_id, "error": "Task unavailable; inspect local worker logs."})
    return {"id": run_id, "status_url": f"/matches/{run_id}"}

@app.get("/matches/{run_id}")
def read_match(run_id: str):
    result = get_run(run_id)
    if result is None:
        raise HTTPException(404, "Match run not found")
    return result

