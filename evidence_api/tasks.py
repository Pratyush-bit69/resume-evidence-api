import os
from celery import Celery
from .matching import match
from .store import update_run

celery = Celery("evidence", broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"))
celery.conf.update(task_always_eager=os.getenv("TASKS_EAGER", "1") == "1", task_eager_propagates=True, task_serializer="json", accept_content=["json"])

@celery.task(name="evidence.match")
def analyze(run_id, job_description, evidence_snapshot):
    update_run(run_id, "running")
    try:
        result = match(job_description, evidence_snapshot)
        update_run(run_id, "completed", result)
        return result
    except Exception:
        update_run(run_id, "failed", {"error": "Analysis failed; inspect worker logs."})
        raise

