import json
from datetime import datetime, timedelta, timezone
import psycopg
from psycopg.rows import dict_row
from app.config import settings

def connect():
    dsn=settings.database_url.replace("postgresql+psycopg://","postgresql://",1)
    return psycopg.connect(dsn,connect_timeout=5,row_factory=dict_row)

def initialize_database():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS ocr_jobs(
        id TEXT PRIMARY KEY, filename TEXT NOT NULL, file_size BIGINT NOT NULL DEFAULT 0,
        status TEXT NOT NULL, result JSONB, error TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        db.execute("CREATE INDEX IF NOT EXISTS ocr_jobs_created_idx ON ocr_jobs(created_at DESC)")
        db.execute("CREATE INDEX IF NOT EXISTS ocr_jobs_status_idx ON ocr_jobs(status)")

def database_health():
    with connect() as db: db.execute("SELECT 1")

def create_job(job_id,filename,size):
    with connect() as db:
        db.execute("INSERT INTO ocr_jobs(id,filename,file_size,status) VALUES(%s,%s,%s,'queued')",(job_id,filename[:255],size))

def update_job(job_id,status,result=None,error=None):
    payload=json.dumps(result,ensure_ascii=False) if result is not None else None
    with connect() as db:
        db.execute("UPDATE ocr_jobs SET status=%s,result=%s::jsonb,error=%s,updated_at=NOW() WHERE id=%s",
                   (status,payload,error[:1000] if error else None,job_id))

def _iso(row):
    if row:
        for key in ("created_at","updated_at"):
            if row.get(key): row[key]=row[key].isoformat()
    return row

def get_job(job_id):
    with connect() as db:
        row=db.execute("SELECT id AS job_id,filename,file_size,status,result,error,created_at,updated_at FROM ocr_jobs WHERE id=%s",(job_id,)).fetchone()
    return _iso(row)

def list_jobs(limit=20):
    limit=max(1,min(int(limit),100))
    with connect() as db:
        rows=db.execute("SELECT id AS job_id,filename,file_size,status,created_at,updated_at FROM ocr_jobs ORDER BY created_at DESC LIMIT %s",(limit,)).fetchall()
    return [_iso(row) for row in rows]

def job_counts():
    with connect() as db: rows=db.execute("SELECT status,COUNT(*) AS total FROM ocr_jobs GROUP BY status").fetchall()
    counts={r["status"]:r["total"] for r in rows}
    return {"total":sum(counts.values()),"queued":counts.get("queued",0),"started":counts.get("started",0),
            "finished":counts.get("finished",0),"failed":counts.get("failed",0)}

def prune_old_jobs(days=30):
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    with connect() as db:
        cur=db.execute("DELETE FROM ocr_jobs WHERE created_at < %s AND status IN ('finished','failed')",(cutoff,))
        return cur.rowcount
