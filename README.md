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
