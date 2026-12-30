# Initial architecture

```text
Clients / approved integrations
          |
      HTTPS proxy
          |
      FastAPI API
       /       \
  PostgreSQL   Redis queue
                   |
              OCR workers (planned)
                   |
           isolated temp storage
```

## Trust boundaries
- The public repository is separate from all private business applications.
- Each integration must use a dedicated, revocable token.
- The API must never receive database credentials for a client business system.
- Future connectors must be opt-in, allowlisted, and limited to specific API operations.
- Raw files require a documented retention and deletion policy.

## Hosting target
The initial sponsorship target is at least 8 GB RAM. Actual minimum resources must be benchmarked before being advertised. Heavy OCR jobs should be queued and isolated rather than run in API request workers.
