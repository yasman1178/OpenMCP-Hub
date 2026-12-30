# OpenMCP Hub

Open-source, self-hosted infrastructure for document processing and automation tools, with a small API and a queued OCR worker.

**Status:** early development; not production-ready.

## Current implementation
- FastAPI service with health and Redis readiness checks.
- Authenticated OCR upload and job-status endpoints.
- Redis-backed RQ queue and a separate worker container.
- Tesseract OCR for Arabic and English images and PDFs.
- PDF page, upload size, image pixel, queue length, and job-time limits.
- PostgreSQL and Redis services in Docker Compose.

OCR is performed locally by Tesseract; no paid OCR API is called. PDF pages are rendered with PyMuPDF. OCR output is kept in Redis job results for 24 hours; source files are deleted by the worker after processing. Failed jobs retain diagnostic details only in worker logs.

## Quick start
Copy the template and set unique secrets:
```bash
cp .env.example .env
openssl rand -hex 32
```
Generate a second independent value for INTERNAL_API_TOKEN. Set a strong POSTGRES_PASSWORD and keep .env private.

Start the stack:
```bash
docker compose up -d --build
```

Check API health:
```bash
curl http://localhost:8080/health
```

Submit an OCR document (replace the token and file path):
```bash
curl -X POST http://localhost:8080/v1/ocr/jobs \
  -H "Authorization: Bearer YOUR_INTERNAL_API_TOKEN" \
  -F "file=@./document.pdf"
```

Check a job:
```bash
curl http://localhost:8080/v1/ocr/jobs/JOB_ID \
  -H "Authorization: Bearer YOUR_INTERNAL_API_TOKEN"
```

Logs:
```bash
docker compose logs -f api ocr-worker
```

## Limits and security
- Defaults: 20 MB per upload, 20 PDF pages, 25 million image pixels, 100 queued OCR jobs, 10-minute worker timeout.
- API binds to localhost. Put it behind a correctly configured HTTPS reverse proxy before remote access.
- PostgreSQL and Redis are not published to the host.
- Use a unique random bearer token and rotate it if exposed.
- The worker is separate from the API, but this is not yet a hardened hostile-file sandbox. Do not process sensitive or untrusted production documents until isolation, rate limiting, audit logging, and resource controls are independently reviewed.
- Source files are deleted when the worker finishes or fails. A worker crash can leave an orphaned file; add a scheduled cleanup policy before production.
- OCR results expire from Redis after 24 hours. Redis persistence and backup policy must be reviewed before production.

## Project boundaries
This public repository must not contain private business code, customer data, credentials, database dumps, or private keys. Private integrations must be separately allowlisted and explicitly approved by the hosting provider before any sponsored infrastructure is used for them.

## Roadmap
- [ ] Token scopes, per-client rate limits, and audit trail.
- [ ] Orphan upload cleanup and stronger worker sandboxing.
- [ ] Persistent job metadata and result-retention controls.
- [ ] MCP protocol adapter with allowlisted tools.
- [ ] Metrics, admin dashboard, backup/restore, and production hardening.
- [ ] Automated integration tests and resource benchmarks.

## License
Apache-2.0. See LICENSE.
