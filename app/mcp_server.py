import base64,hmac,uuid
from contextlib import asynccontextmanager
from pathlib import Path
from mcp.server import MCPServer
from starlette.responses import JSONResponse
from app.config import settings
from app.database import database_health,get_job,initialize_database,list_jobs
from app.jobs import enqueue_saved_file,redis_connection

mcp=MCPServer("OpenMCP Hub",instructions="Self-hosted OCR processing and service health tools. Submit only documents you are authorized to process.")

@mcp.tool()
def system_status()->dict:
    """Return PostgreSQL and Redis health."""
    checks={"database":False,"redis":False}
    try: database_health(); checks["database"]=True
    except Exception: pass
    try: redis_connection().ping(); checks["redis"]=True
    except Exception: pass
    return {"status":"ok" if all(checks.values()) else "degraded","checks":checks}

@mcp.tool()
def list_recent_ocr_jobs(limit:int=10)->list[dict]:
    """List recent OCR job metadata without document contents."""
    return list_jobs(max(1,min(limit,50)))

@mcp.tool()
def get_ocr_job(job_id:str)->dict:
    """Get status and extracted text for a known OCR job."""
    job=get_job(job_id)
    if not job: return {"error":"Job not found"}
    job.pop("error",None)
    return job

@mcp.tool()
def submit_ocr_document(filename:str,content_base64:str)->dict:
    """Queue a base64 document for OCR; MCP-specific maximum is 4 MiB."""
    if len(filename)>255 or Path(filename).name!=filename: return {"error":"Invalid filename"}
    ext=Path(filename).suffix.lower()
    if ext not in {".pdf",".png",".jpg",".jpeg",".tif",".tiff",".webp"}: return {"error":"Unsupported extension"}
    if len(content_base64)>6*1024*1024: return {"error":"MCP upload limit is 4 MiB"}
    try: data=base64.b64decode(content_base64,validate=True)
    except Exception: return {"error":"Invalid base64 content"}
    if not data or len(data)>4*1024*1024: return {"error":"MCP upload limit is 4 MiB"}
    root=Path(settings.upload_dir); root.mkdir(parents=True,exist_ok=True)
    path=root/f"{uuid.uuid4().hex}{ext}"
    try:
        with path.open("xb") as stream: stream.write(data)
        return {"job_id":enqueue_saved_file(path,filename,len(data)),"status":"queued"}
    except Exception as exc:
        path.unlink(missing_ok=True)
        return {"error":str(exc)[:250]}

class BearerGuard:
    def __init__(self,app): self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            headers=dict(scope.get("headers",[]))
            supplied=headers.get(b"authorization",b"").decode("latin-1")
            if not hmac.compare_digest(supplied,f"Bearer {settings.internal_api_token}"):
                await JSONResponse({"error":"Unauthorized"},status_code=401)(scope,receive,send); return
        await self.app(scope,receive,send)

mcp_http_app=BearerGuard(mcp.streamable_http_app())

@asynccontextmanager
async def mcp_lifespan(app):
    initialize_database()
    async with mcp.session_manager.run(): yield

if __name__=="__main__":
    mcp.run(transport="stdio")
