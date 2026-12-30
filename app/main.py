import hmac,uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,File,Header,HTTPException,Query,Request,UploadFile
from fastapi.responses import HTMLResponse,PlainTextResponse
from app.config import settings
from app.database import database_health,get_job,initialize_database,job_counts,list_jobs
from app.jobs import enqueue_saved_file,redis_connection,validate_header
from app.mcp_server import mcp_http_app,mcp_lifespan

def _has_valid_image_signature(suffix,prefix):
    try:
        validate_header(suffix,prefix)
        return True
    except ValueError:
        return False

def require_token(value):
    if not value or not hmac.compare_digest(value,f"Bearer {settings.internal_api_token}"):
        raise HTTPException(status_code=401,detail="Invalid or missing bearer token")

def rate_limit(request):
    ip=request.client.host if request.client else "unknown"
    redis=redis_connection(); key=f"openmcp:upload:{ip}"
    count=redis.incr(key)
    if count==1: redis.expire(key,60)
    if count>20: raise HTTPException(status_code=429,detail="Upload rate limit exceeded")

@asynccontextmanager
async def lifespan(app):
    async with mcp_lifespan(app): yield

app=FastAPI(title="OpenMCP Hub",description="Self-hosted OCR, automation and MCP tools.",version="1.0.0",lifespan=lifespan)
app.mount("/mcp",mcp_http_app)

@app.get("/")
def root():
    return {"name":"OpenMCP Hub","version":app.version,"status":"ready","dashboard":"/dashboard","mcp":"/mcp"}

@app.get("/dashboard",response_class=HTMLResponse,include_in_schema=False)
def dashboard():
    return HTMLResponse((Path(__file__).parent/"dashboard.html").read_text(encoding="utf-8"))

@app.get("/health")
def health(): return {"status":"ok"}

@app.get("/ready")
def readiness():
    checks={}
    try: database_health(); checks["database"]=True
    except Exception: checks["database"]=False
    try: redis_connection().ping(); checks["redis"]=True
    except Exception: checks["redis"]=False
    if not all(checks.values()): raise HTTPException(status_code=503,detail={"status":"not_ready","checks":checks})
    return {"status":"ready","checks":checks}

@app.get("/v1/metrics")
def metrics(authorization:str|None=Header(default=None)):
    require_token(authorization); return {"service":"openmcp-hub","jobs":job_counts()}

@app.get("/metrics",response_class=PlainTextResponse)
def prometheus_metrics(authorization:str|None=Header(default=None)):
    require_token(authorization); counts=job_counts()
    lines=["# HELP openmcp_ocr_jobs_total OCR jobs by status","# TYPE openmcp_ocr_jobs_total gauge"]
    lines += [f'openmcp_ocr_jobs_total{{status="{s}"}} {counts[s]}' for s in ("queued","started","finished","failed")]
    lines.append(f'openmcp_ocr_jobs_all {counts["total"]}')
    return "\n".join(lines)+"\n"

@app.post("/v1/ocr/jobs",status_code=202)
async def create_ocr_job(request:Request,file:UploadFile=File(...),authorization:str|None=Header(default=None)):
    require_token(authorization); rate_limit(request)
    filename=Path(file.filename or "").name
    suffix=Path(filename).suffix.lower()
    path=Path(settings.upload_dir); path.mkdir(parents=True,exist_ok=True)
    stored=path/f"{uuid.uuid4().hex}{suffix}"; total=0
    try:
        with stored.open("xb") as output:
            while chunk:=await file.read(1024*1024):
                total+=len(chunk)
                if total>settings.max_upload_mb*1024*1024: raise HTTPException(status_code=413,detail="File exceeds configured upload limit")
                output.write(chunk)
        try: job_id=enqueue_saved_file(stored,filename,total)
        except ValueError as exc: raise HTTPException(status_code=415,detail=str(exc))
        except RuntimeError as exc: raise HTTPException(status_code=429,detail=str(exc))
        return {"job_id":job_id,"status":"queued"}
    except Exception:
        stored.unlink(missing_ok=True); raise
    finally: await file.close()

@app.get("/v1/ocr/jobs")
def recent_jobs(limit:int=Query(default=20,ge=1,le=100),authorization:str|None=Header(default=None)):
    require_token(authorization); items=list_jobs(limit); return {"items":items,"count":len(items)}

@app.get("/v1/ocr/jobs/{job_id}")
def read_job(job_id:str,authorization:str|None=Header(default=None)):
    require_token(authorization)
    if not job_id or len(job_id)>100: raise HTTPException(status_code=404,detail="Job not found")
    job=get_job(job_id)
    if not job: raise HTTPException(status_code=404,detail="Job not found")
    if job["status"]=="failed": job["error"]="OCR processing failed; check worker logs for diagnostics."
    return job
