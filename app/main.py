from fastapi import FastAPI
from app.config import settings

app = FastAPI(
    title="OpenMCP Hub",
    description="Self-hosted open infrastructure for document processing and MCP tools.",
    version="0.1.0",
)


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "OpenMCP Hub",
        "version": app.version,
        "environment": settings.app_env,
        "status": "development-scaffold",
    }


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def readiness():
    # TODO: verify PostgreSQL and Redis connectivity before production use.
    return {"status": "not-yet-verified", "dependencies_checked": False}
