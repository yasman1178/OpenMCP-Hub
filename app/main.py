import hmac
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from redis import Redis
from rq import Queue
from rq.job import Job
from rq.exceptions import NoSuchJobError

from app.config import settings
from app.ocr import process_document

app = FastAPI(
    title="OpenMCP Hub",
    description="Self-hosted open infrastructure for document processing and MCP tools.",
    version="0.2.0",
)

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}
MAX_QUEUE_LENGTH = 100
CHUNK_SIZE = 1024 * 1024


def redis_connection():
    return Redis.from_url(settings.redis_url, socket_connect_timeout=3, socket_timeout=3)


def require_token(authorization: str | None):
    expected = f"Bearer {settings.internal_api_token}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token")


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "OpenMCP Hub",
        "version": app.version,
        "environment": settings.app_env,
        "status": "development",
    }


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def readiness():
    try:
        redis_connection().ping()
    except Exception:
        raise HTTPException(status_code=503, detail="Redis is unavailable")
    return {"status": "ready", "dependencies_checked": ["redis"]}


@app.post("/v1/ocr/jobs", status_code=202, tags=["ocr"])
async def create_ocr_job(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
):
    require_token(authorization)
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file extension")

    connection = redis_connection()
    queue = Queue("ocr", connection=connection)
    if len(queue) >= MAX_QUEUE_LENGTH:
        raise HTTPException(status_code=429, detail="OCR queue is full; retry later")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_path = upload_dir / f"{uuid.uuid4().hex}{suffix}"
    total = 0
    prefix = b""
    try:
        with stored_path.open("xb") as destination:
            while chunk := await file.read(CHUNK_SIZE):
                total += len(chunk)
                if total > settings.max_upload_mb * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="File exceeds configured upload limit")
                if len(prefix) < 8:
                    prefix += chunk[: 8 - len(prefix)]
                destination.write(chunk)

        if total == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        if suffix == ".pdf" and not prefix.startswith(b"%PDF-"):
            raise HTTPException(status_code=415, detail="File content is not a valid PDF")
        if suffix != ".pdf" and not (
            prefix.startswith(b"\x89PNG\r\n\x1a\n")
            or prefix.startswith(b"\xff\xd8\xff")
            or prefix.startswith((b"II*\x00", b"MM\x00*"))
            or (suffix == ".webp" and prefix.startswith(b"RIFF") and prefix[8:12] == b"WEBP")
        ):
            raise HTTPException(status_code=415, detail="File content is not a supported image")

        job = queue.enqueue(
            process_document,
            str(stored_path),
            suffix,
            job_timeout=600,
            result_ttl=86400,
            failure_ttl=86400,
        )
        return {"job_id": job.id, "status": "queued"}
    except Exception:
        stored_path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()


@app.get("/v1/ocr/jobs/{job_id}", tags=["ocr"])
def get_ocr_job(job_id: str, authorization: str | None = Header(default=None)):
    require_token(authorization)
    if not job_id or len(job_id) > 100:
        raise HTTPException(status_code=404, detail="Job not found")
    try:
        job = Job.fetch(job_id, connection=redis_connection())
    except (NoSuchJobError, ValueError):
        raise HTTPException(status_code=404, detail="Job not found")

    status = job.get_status(refresh=True)
    payload = {"job_id": job.id, "status": status}
    if status == "finished":
        payload["result"] = job.return_value()
    elif status == "failed":
        payload["error"] = "OCR processing failed; check worker logs for the diagnostic."
    return payload
