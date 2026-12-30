# Security Policy

OpenMCP Hub is an early self-hosted MVP, not a certified production service. Do not expose it to untrusted networks or process confidential documents until the production security gate in the deployment guide is complete.

## Reporting
Please do not publish exploitable vulnerability details in public issues. Use GitHub's private vulnerability reporting for this repository if available, or contact the maintainers privately through the repository profile.

## Current security boundaries
- REST and Streamable HTTP MCP use one shared bearer token.
- The API host port is loopback-bound by default; Caddy is an optional HTTPS edge.
- PostgreSQL and Redis are not published on host ports.
- Upload extension, file signature, size, image pixel count, PDF page count, queue depth, and processing time are bounded.
- OCR workers run in restricted containers, but this is not a hostile-file sandbox.

## Required before production
- Scoped identities, token rotation, per-identity quotas, and audit logs.
- Host firewall, timely OS/container updates, HTTPS, and secret rotation.
- OS-level worker isolation, malware scanning, and security/load testing.
- Off-host backups with tested restore, plus documented retention and privacy policies.
- Review provider acceptable-use terms and obtain written approval for sponsored workloads.
