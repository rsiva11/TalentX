# MongoDB environments: local development vs Atlas

TalentX's default Compose stack contains Redis and application services. MongoDB for
**development only** is provided by `docker-compose.dev.yml`. No localhost database
should be used as a substitute for Atlas in staging or production.

## Local Windows / PowerShell development

From `backend/`:

```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d mongo
docker compose -f docker-compose.yml -f docker-compose.dev.yml ps mongo
```

Use `MONGODB_URI=mongodb://127.0.0.1:27017` in `backend/.env` for **local
host-side Python**, or override it in just the current PowerShell session:

```powershell
$env:MONGODB_URI = "mongodb://127.0.0.1:27017"
python scripts/verify_phase9_runtime.py --check-chromadb --check-inference
```

When finished, `Remove-Item Env:\MONGODB_URI` restores the environment-variable
behavior. An explicit `MONGODB_URI` in `.env` remains unchanged.

The application and worker services in the **development Compose override** connect
through `mongodb://mongo:27017` because the host's `127.0.0.1` is not the same
loopback as a container's.

`docker compose ... down` removes containers but **does not remove** the MongoDB
named volume. Avoid `down -v` unless you intend to delete development data.

## Staging and production: use Atlas, not the development container

Use `docker-compose.yml` with `docker-compose.prod.yml` and a production
`MONGODB_URI` stored in the deployment secret configuration. Never include
`docker-compose.dev.yml` in production deployment.

For Atlas SRV URIs, ensure the deployment network can:

1. Resolve `_mongodb._tcp.<cluster-host>` SRV records and applicable TXT records
   using the normal system resolver.
2. Open outbound TCP connections and complete verified TLS handshakes to **every**
   node returned by SRV (typically port 27017).
3. Reach Atlas from an address on the project's IP access list or via its configured
   private connectivity.

A successful TCP connection is **not** evidence of successful TLS; do not disable
TLS validation, hard-code one replica member, or globally force a public DNS resolver
inside application code. If DNS or TLS fails, repair the deployment DNS/network
path or Atlas private connectivity before claiming production readiness.

The Phase 9 smoke check validates synthetic checkpoint persistence and optional
local ChromaDB/Ollama availability; it does **not** certify Atlas or deployment
readiness when run against local MongoDB.
