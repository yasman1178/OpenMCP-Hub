# Architecture

- **API**: FastAPI REST, dashboard, metrics, and mounted MCP endpoint.
- **MCP**: official MCP Python SDK, Streamable HTTP under `/mcp`, bearer-token protected.
- **PostgreSQL**: durable job state and OCR results.
- **Redis**: RQ queue and short-lived rate-limit counters.
- **OCR worker**: separate container; marks jobs started/finished/failed and deletes source files.
- **Cleanup**: hourly orphan-file cleanup and 30-day retention for terminal job records.

## Job lifecycle
1. API/MCP validates extension, size and file signature.
2. File is saved under a random UUID name.
3. PostgreSQL stores a queued job and Redis receives an RQ task with the same ID.
4. Worker runs local Tesseract/PyMuPDF and stores structured results in PostgreSQL.
5. Source file is deleted after success/failure.
6. Cleanup removes files older than 24h and terminal metadata older than 30 days.

## Trust boundaries
Only the API publishes a loopback-bound port. PostgreSQL and Redis are private. REST and MCP share one bearer token in this MVP. MCP exposes no arbitrary filesystem or shell access. MCP document submission is capped at 4 MiB.

## Scaling
Workers can be replicated against shared Postgres/Redis and shared storage. For multi-host deployment, replace the shared volume with authenticated object storage and add tenant isolation, scoped credentials, and coordinated cleanup.
