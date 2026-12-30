# Architecture

```text
Approved client
     |
 localhost-bound FastAPI API -- Bearer token
     |                          |
     |                       Redis / RQ
     |                          |
 shared temporary volume    OCR worker
                                |
                         Tesseract + PyMuPDF
                                |
                         Redis job result (24h)
```

## OCR lifecycle
1. API authenticates the request and accepts only supported file extensions and matching file signatures.
2. Upload size and queue length are bounded before enqueueing.
3. A random server-generated filename is written to a shared named volume.
4. The worker validates the actual image/PDF, enforces page and pixel limits, and performs local Tesseract OCR.
5. The worker deletes the source file in a finally block. RQ stores the result for 24 hours.

## Trust boundaries
- API and OCR worker are separate containers; they share only the upload volume and Redis.
- PostgreSQL and Redis are private to the Compose network.
- The public repository is separate from all private business applications.
- Each future integration must use a dedicated, revocable token with least-privilege scopes.
- The current single bearer token is a bootstrap control, not a complete multi-tenant authorization system.
- The worker is not yet a hardened sandbox. Production requires stronger CPU/memory limits, rate limits, audit logs, orphan-file cleanup, and security review.

## Hosting target
The sponsorship target is at least 8 GB RAM, but actual minimum resources must be benchmarked. Heavy OCR jobs are queued rather than run inside API request workers.
