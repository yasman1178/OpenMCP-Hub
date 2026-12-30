from pathlib import Path
from redis import Redis
from rq import Queue,Worker
from app.config import settings
from app.database import initialize_database,update_job
from app.ocr import process_document

def process_ocr_job(job_id,file_path,suffix):
    update_job(job_id,"started")
    try:
        result=process_document(file_path,suffix)
        update_job(job_id,"finished",result=result)
        return result
    except Exception as exc:
        update_job(job_id,"failed",error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        Path(file_path).unlink(missing_ok=True)

if __name__=="__main__":
    initialize_database()
    connection=Redis.from_url(settings.redis_url)
    Worker([Queue("ocr",connection=connection)],connection=connection).work(with_scheduler=False)
