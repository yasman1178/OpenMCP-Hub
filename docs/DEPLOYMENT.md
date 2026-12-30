# Deployment guide

## Scope and prerequisites
This guide deploys OpenMCP Hub to a Linux host you control. It does not provision a VPS, register a domain, or guarantee free hosting. Confirm the provider permits document processing and the expected CPU/RAM/disk usage.

Recommended baseline: 8 GB RAM, 2+ vCPU, SSD/NVMe storage, Docker Engine with the Compose plugin, a static public IPv4 address, and a DNS name. The compose resource limits are initial guardrails, not capacity guarantees.

## 1. Prepare the host
- Use a supported Ubuntu LTS/Debian release and a non-root administrator with sudo.
- Apply OS security updates and enable a host firewall.
- Allow inbound TCP 22 only from your administration IP; allow TCP 80/443 for the HTTPS proxy.
- Install Docker Engine and the Docker Compose plugin from the official Docker repository.
- Point the DNS A/AAAA records for your chosen hostname to the host. Do not publish the service until DNS resolves correctly.

## 2. Configure secrets
Clone the public repository, copy `.env.example` to `.env`, and set unique random values for `APP_SECRET_KEY`, `INTERNAL_API_TOKEN`, and `POSTGRES_PASSWORD`. The password in `DATABASE_URL` must match `POSTGRES_PASSWORD`. Set `DOMAIN` to the DNS hostname.

Keep the environment file private:
```bash
chmod 600 .env
```
Do not put secrets in Git, issue reports, screenshots, or shell history.

## 3. Start locally, then enable HTTPS
First start the application without public ingress:
```bash
docker compose up -d --build
docker compose ps
curl --fail http://127.0.0.1:8080/ready
```
After readiness succeeds and DNS is correct, start the Caddy edge proxy:
```bash
docker compose --profile edge up -d
```
Caddy obtains TLS certificates automatically. Confirm HTTPS works before sharing the endpoint. Keep port 8080 closed to the public internet; it is bound to loopback by Compose.

## 4. Verify the service
- Open `https://YOUR_DOMAIN/health` and `/ready`.
- Open `https://YOUR_DOMAIN/dashboard`, enter the bearer token, and confirm metrics load.
- Submit a non-sensitive sample image and PDF in Arabic and English.
- Verify queued -> started -> finished states and extracted text.
- Connect a trusted MCP client to `https://YOUR_DOMAIN/mcp` with the bearer header.
- Confirm Postgres/Redis are not exposed on public host ports.

## 5. Backups and recovery
Create backups regularly and copy them off the host:
```bash
./scripts/backup.sh
```
Test restore on a separate staging instance before relying on backups:
```bash
./scripts/restore.sh ./backups/openmcp_YYYYMMDDTHHMMSSZ.dump
```
The restore script overwrites existing database objects. Upload files are ephemeral and are deleted after OCR; back up only if your operational policy changes that behavior. Define a retention and privacy policy before real user documents are processed.

## 6. Upgrade and rollback
- Review release notes and back up the database before upgrades.
- Pull the intended tagged version, rebuild, and verify `/ready` and an OCR smoke test.
- Keep the previous image/tag and a tested database backup for rollback.
- Never auto-upgrade production without a maintenance window and a recovery plan.

## Production gate
The current shared bearer token is not multi-tenant or scoped. Before accepting untrusted users or confidential files, add identity/scoped tokens, audit logging, stronger worker sandboxing, malware scanning, rate limits per identity, off-host encrypted backups, privacy/retention controls, and independent security/load testing. Provider permission for the workload must be explicit. No private commercial integration should run on sponsored resources without written approval.
