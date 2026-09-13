FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY evidence_api ./evidence_api
RUN pip install --no-cache-dir . && useradd --create-home app && mkdir /data && chown app /data
USER app
ENV EVIDENCE_DB=/data/evidence.sqlite3
CMD ["uvicorn", "evidence_api.main:app", "--host", "0.0.0.0", "--port", "8000"]

