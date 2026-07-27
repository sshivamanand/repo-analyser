# CodeLens AI

Point it at a GitHub repo URL, ask questions about the codebase in plain English, get
grounded answers with file/line citations. A small RAG (Retrieval-Augmented Generation)
app: clone → chunk → embed → store in Postgres/pgvector → retrieve → answer via Gemini.

See [PLAN.md](PLAN.md) for the full phased build plan, architecture decisions, and current status.

## Stack

- **Backend**: FastAPI (Python), runs natively (venv) — see below for why
- **Frontend**: React + Vite + Tailwind CSS, containerized (Docker)
- **Database**: Postgres + pgvector — your local native Postgres install
- **AI**: Gemini (`gemini-2.5-flash` for chat, `text-embedding-004` for embeddings)

## Why the backend isn't in Docker

Postgres runs as a native Homebrew install on `localhost:5432`, not a container. A
containerized backend can't reach `localhost` on the host without extra Docker networking
(`host.docker.internal`) and loosening Postgres's auth config (`pg_hba.conf`) — avoidable
entirely by just running the backend directly on the host. The frontend stays in Docker
since its API calls happen from the browser (which already has normal host access), so it
has no such issue.

## Setup

### 1. Database (one-time)

Requires a local Postgres with the `pgvector` extension available (`brew install pgvector`
if you don't have it). Create the role/database and load the schema:

```bash
psql -h 127.0.0.1 -p 5432 -U "$USER" -d postgres -c "CREATE ROLE codelens LOGIN PASSWORD 'codelens';"
psql -h 127.0.0.1 -p 5432 -U "$USER" -d postgres -c "CREATE DATABASE codelens OWNER codelens;"
psql -h 127.0.0.1 -p 5432 -U "$USER" -d codelens -f backend/init.sql
psql -h 127.0.0.1 -p 5432 -U "$USER" -d codelens -c "GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO codelens; GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO codelens;"
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in GEMINI_API_KEY
uvicorn app.main:app --reload
```

Runs at `http://localhost:8000`. Check `curl http://localhost:8000/health`.

### 3. Frontend

```bash
docker compose up --build frontend
```

Runs at `http://localhost:5173`.

## Repository layout

```
backend/    FastAPI app, RAG pipeline services, Postgres schema (init.sql)
frontend/   React + Vite SPA
PLAN.md     Phased build plan and status
```
