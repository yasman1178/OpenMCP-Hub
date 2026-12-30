# Security Policy

This is an early development scaffold. Do not expose it to untrusted networks or process sensitive documents until the security roadmap is complete.

## Reporting
Do not publish exploitable vulnerabilities in public issues. Use the private vulnerability reporting feature on GitHub once enabled.

## Before production
- Configure HTTPS and a reverse proxy.
- Use unique strong secrets per environment.
- Keep PostgreSQL and Redis on private container networking.
- Implement authentication, authorization scopes, rate limits, and audit logging.
- Validate uploads and enforce size, CPU, memory, and time limits.
- Isolate OCR workers and temporary files.
- Configure backups and test restoration.
- Keep dependencies and container images updated.
