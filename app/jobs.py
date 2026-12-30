import uuid
from pathlib import Path
from redis import Redis
from rq import Queue
from app.config import settings
from app.database import create_job,update_job
from app.worker import process_ocr_job

ALLOWED={".pdf",".png",".jpg",".jpeg",".tif",".tiff",".webp"}
def redis_connection():
    return Redis.from_url(settings.redis_url,socket_connect_timeout=3,socket_timeout=3)

def validate_header(ext,prefix):
    if ext==".pdf": ok=prefix.startswith(b"%PDF-")
    else:
        signatures={".png":b"\x89PNG\r\n\x1a\n",".jpg":b"\xff\xd8\xff",".jpeg":b"\xff\xd8\xff",
                    ".tif":(b"II*\x00",b"MM\x00*"),".tiff":(b"II*\x00",b"MM\x00*")}
        if ext in (".tif",".tiff"): ok=prefix.startswith(signatures[ext])
        elif ext==".webp": ok=prefix.startswith(b"RIFF") and prefix[8:12]==b"WEBP"
        else: ok=prefix.startswith(signatures.get(ext,b"invalid"))
    if not ok: raise ValueError("File content does not match its extension")

def enqueue_saved_file(path,filename,size):
    ext=Path(filename).suffix.lower()
    if ext not in ALLOWED: raise ValueError("Unsupported file extension")
    if size<=0: raise ValueError("Uploaded file is empty")
    if size>settings.max_upload_mb*1024*1024: raise ValueError("File exceeds configured upload limit")
    with Path(path).open("rb") as stream: validate_header(ext,stream.read(12))
    queue=Queue("ocr",connection=redis_connection())
    if len(queue)>=100: raise RuntimeError("OCR queue is full; retry later")
    job_id=uuid.uuid4().hex
    create_job(job_id,filename,size)
    try:
        queue.enqueue(process_ocr_job,job_id,str(path),ext,job_id=job_id,job_timeout=600,result_ttl=86400,failure_ttl=86400)
    except Exception as exc:
        update_job(job_id,"failed",error="Unable to queue OCR job")
        Path(path).unlink(missing_ok=True)
        raise RuntimeError("Unable to queue OCR job") from exc
    return job_id
