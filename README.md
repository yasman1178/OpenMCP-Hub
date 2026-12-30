# OpenMCP Hub

Open-source, self-hosted infrastructure for OCR and automation: REST API, official MCP server, Redis queue, PostgreSQL job store, isolated OCR worker, dashboard, metrics, and Docker Compose.

**Status:** feature-complete self-hosted MVP. CI verifies Python compilation, tests, and container build. It is not a certified production service; real-host validation, security review, backups, and load tests remain necessary before sensitive or high-volume use.

## Included
- FastAPI health/readiness and authenticated OCR REST endpoints.
- Official MCP Python SDK over Streamable HTTP at `/mcp`.
- MCP tools for health, document submission, recent jobs, and job results.
- Browser control dashboard at `/dashboard`; token is held in page memory only.
- Tesseract Arabic/English OCR for images and PDFs, with PyMuPDF rendering.
- PostgreSQL persistence for job metadata and extracted results.
- Redis/RQ asynchronous worker, per-IP upload rate limit, queue cap and worker timeout.
- JSON counters and Prometheus text metrics.
- Hourly orphan-upload cleanup and 30-day retention for completed/failed job records.
- Docker CPU/memory limits, read-only app containers, dropped Linux capabilities, and private DB/Redis.

## Quick start
```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 32
openssl rand -hex 32
openssl rand -hex 32
```
Set the three generated values as `APP_SECRET_KEY`, `INTERNAL_API_TOKEN`, and `POSTGRES_PASSWORD`. Set the same database password in `POSTGRES_PASSWORD` and `DATABASE_URL`. Never commit `.env`.

```bash
docker compose up -d --build
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8080/ready
```
Open `http://127.0.0.1:8080/dashboard` and enter the API token.

## HTTPS deployment
For a server with a DNS name pointed to it, set `DOMAIN` in `.env`, open inbound TCP 80/443 (and UDP 443 if HTTP/3 is desired), then start the optional Caddy edge proxy:

```bash
docker compose --profile edge up -d --build
```

Caddy obtains and renews TLS certificates automatically. The API remains bound to loopback on the host; only Caddy publishes public web ports. See [deployment guide](docs/DEPLOYMENT.md). A VPS, domain, and provider account are not included or provisioned by this repository.

## REST examples
```bash
curl -X POST http://localhost:8080/v1/ocr/jobs \
  -H "Authorization: Bearer YOUR_INTERNAL_API_TOKEN" \
  -F "file=@./document.pdf"
curl http://localhost:8080/v1/ocr/jobs?limit=20 \
  -H "Authorization: Bearer YOUR_INTERNAL_API_TOKEN"
curl http://localhost:8080/v1/ocr/jobs/JOB_ID \
  -H "Authorization: Bearer YOUR_INTERNAL_API_TOKEN"
```

## MCP
Endpoint: `http://localhost:8080/mcp` (Streamable HTTP, bearer protected). Tools:
- `system_status`
- `submit_ocr_document` (base64 input, max 4 MiB)
- `list_recent_ocr_jobs`
- `get_ocr_job`

Example host configuration:
```json
{
  "mcpServers": {
    "openmcp-hub": {
      "url": "http://localhost:8080/mcp",
      "headers": {"Authorization": "Bearer YOUR_INTERNAL_API_TOKEN"}
    }
  }
}
```
For local trusted stdio use: `python -m app.mcp_server`.

## Operations
- `GET /health`: liveness.
- `GET /ready`: PostgreSQL and Redis readiness.
- `GET /v1/metrics`: authenticated JSON job counters.
- `GET /metrics`: authenticated Prometheus metrics.
- `docker compose logs -f api ocr-worker cleanup`: logs.
- `scripts/backup.sh`: create a PostgreSQL custom-format backup.
- `scripts/restore.sh BACKUP_FILE`: restore a backup (destructive to existing database contents).

Files are deleted after processing or failure; cleanup deletes orphan files older than 24 hours. Completed/failed job records and OCR output are retained for 30 days. Configure and test database backups and restore.

## Security boundaries
The MVP uses one shared bearer token, not multi-user identity or scoped tokens. API port binds to localhost. Put it behind HTTPS before remote access; never publish Postgres/Redis. Worker container limits are not a hostile-file sandbox. Before production, add scoped identities, audit logs, host firewall/updates, OS-level sandboxing, malware scanning, tested off-host backups, retention/privacy policy, and security/load testing. Do not process confidential documents until those controls are reviewed.

This public project is separate from private business systems. No private project code, customer data, credentials, or keys belong here.

## Development
```bash
pip install -r requirements.txt
pytest -q
```
GitHub Actions builds the container and runs tests on pushes and pull requests.

## License
Apache-2.0. See [LICENSE](LICENSE).
