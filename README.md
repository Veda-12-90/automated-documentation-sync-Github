# Automated Documentation Sync

## Local development

This repository is under implementation. T01–T21 add the project foundation and local
deployment scaffolding, but production hosting, GitHub credentials, private AI runtime,
audit storage, and proposal storage remain blocked.

```powershell
uv sync --extra dev --python 3.12
.venv\Scripts\python.exe -m pytest -ra
```

## Local Docker Compose

Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD`, and run:

```powershell
docker compose up --build
```

API health endpoint:

```text
http://localhost:8000/health
```

Stop services:

```powershell
docker compose down
```

The private AI runtime is not configured or enabled. Redis/PostgreSQL containers are
local-capstone services only; production durability, audit grants, retention, ingress,
and webhook credentials require separately approved decisions.

### Local demo workflow

The API provides a mock workflow. Set `DOCSYNC_GITHUB_WEBHOOK_SECRET` and send a signed
push payload with `changed_files`:

```powershell
$secret = "test-local-webhook-secret"
$payload = '{"repository":{"full_name":"owner/repository"},"ref":"refs/heads/main","before":"1111111111111111111111111111111111111111","after":"2222222222222222222222222222222222222222","changed_files":[{"path":"src/app.py","status":"modified"}]}'
$signature = "sha256=" + (python -c "import hashlib,hmac; print(hmac.new(b'$secret', r'$payload'.encode(), hashlib.sha256).hexdigest())")
curl -X POST http://localhost:8000/webhooks/github -H "X-GitHub-Event: push" -H "X-GitHub-Delivery: demo-1" -H "X-Hub-Signature-256: $signature" -H "Content-Type: application/json" --data-raw $payload
```

Inspect proposals and audit events:

```powershell
curl http://localhost:8000/proposals
curl http://localhost:8000/audit
```

Approve, reject, or mock-publish a returned proposal with `/approve`, `/reject`, or
`/publish`. This local flow uses in-memory state and mock GitHub publishing only.

### Automatic local commit demo

The repository includes a post-commit hook that sends each local commit to the mock
webhook API. Start the API explicitly for the first commit; the hook will start it if
needed and keep the local proposal available:

```powershell
$env:DOCSYNC_GITHUB_WEBHOOK_SECRET="test-local-webhook-secret"
.venv\Scripts\python.exe -m uvicorn docsync.api.app:app --host 127.0.0.1 --port 8002
```

Create a source change and commit it. The hook prints the proposal ID. Approve and
publish that proposal, and create a local documentation demo file:

```powershell
.venv\Scripts\python.exe scripts/local_demo_sync.py --commit <commit-sha> --approve --publish
```

Generated demo documentation appears under `docs/demo-updates/`. This is local sample
automation; GitHub push events and an external AI provider are not contacted.
