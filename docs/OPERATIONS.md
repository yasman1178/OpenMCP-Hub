# Operations checklist

## First start
- [ ] Generate independent secrets and keep `.env` private.
- [ ] Confirm API is bound to localhost; DB and Redis have no published ports.
- [ ] Start Compose and confirm all containers are healthy/running.
- [ ] Confirm `/ready` reports PostgreSQL and Redis ready.
- [ ] Submit Arabic and English image/PDF samples and verify job lifecycle and cleanup.
- [ ] Verify dashboard and MCP tools with a trusted client.

## Before production
- [ ] HTTPS reverse proxy, host firewall, automatic security updates.
- [ ] Scoped identities, token rotation, audit logging and per-client quotas.
- [ ] Hostile-file sandboxing, malware scanning and resource/load tests.
- [ ] Database backup and tested restore; documented retention/privacy policy.
- [ ] Review sponsor/provider acceptable-use terms before hosting public workloads.
