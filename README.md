# OpenMCP Hub

Open-source, self-hosted infrastructure for exposing document-processing and automation tools through a small API and an MCP-compatible service layer.

**Status:** early development scaffold; not production-ready.

## Goals
- Docker Compose deployment on a self-managed Linux host.
- Health and readiness endpoints.
- PostgreSQL metadata storage and Redis queue foundation.
- A future isolated OCR pipeline for images and multi-page PDFs.
- A future MCP adapter with explicit tool allowlists.
- Per-integration credentials, scopes, quotas, and audit logs.

## Current implementation
This initial repository contains a minimal FastAPI service, health endpoints, Docker Compose services for PostgreSQL and Redis, configuration templates, and security documentation. OCR workers, MCP protocol tools, authentication middleware, and production hardening are not yet implemented.

## Quick start
```bash
cp .env.example .env
```

Generate independent secrets (run twice, using a different value each time):
```bash
openssl rand -hex 32
```

Put the generated values in `.env` as `APP_SECRET_KEY` and `INTERNAL_API_TOKEN`. Set a strong `POSTGRES_PASSWORD` too.

Start:
```bash
docker compose up -d --build
```

Check:
```bash
curl http://localhost:8080/health
```

Logs:
```bash
docker compose logs -f api
```

## Security boundaries
- This public repository must never contain customer data, private application code, credentials, database dumps, or private keys.
- Do not expose PostgreSQL or Redis ports publicly.
- Bind the API to localhost and put it behind a properly configured HTTPS reverse proxy before internet access.
- Give every integration a separate, revocable, least-privilege token.
- Do not connect private business systems until the connector is explicitly allowlisted and the host provider's terms permit that workload.
- Uploaded documents are untrusted input. OCR must run with resource limits and isolated temporary storage before production use.

## Roadmap
- [ ] Authentication middleware, token scopes, rate limiting, and audit trail.
- [ ] OCR worker for images and multi-page PDFs.
- [ ] Bounded queue, retries, job status, and retention policy.
- [ ] MCP adapter with allowlisted tools.
- [ ] Metrics and admin dashboard.
- [ ] Automated integration tests, backups, and deployment hardening.

## License
Apache-2.0. See [LICENSE](LICENSE).
