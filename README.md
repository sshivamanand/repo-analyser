# CodeLens AI

Point it at a public GitHub repo URL, ask questions about the codebase in plain English,
get grounded answers streamed back with exact file/line citations — no more grepping
through an unfamiliar repo to figure out how something works.

A Retrieval-Augmented Generation (RAG) app: clone → chunk → embed → store in
Postgres/pgvector → retrieve → construct context → answer via Gemini, streamed.

`FastAPI` · `React` · `PostgreSQL + pgvector` · `Gemini API` · `Docker`

See [PLAN.md](PLAN.md) for the full phased build plan and verification history, and
[INFORMATION.md](INFORMATION.md) *(local-only, gitignored)* for a deep-dive on every
architecture decision, tradeoff, and bug hit along the way.

## How it works

```mermaid
flowchart LR
    A[GitHub URL] --> B[Shallow clone]
    B --> C[Parse + filter files]
    C --> D[Chunk into overlapping<br/>line windows]
    D --> E[Embed via Gemini]
    E --> F[(Postgres + pgvector)]

    Q[User question] --> G[Embed question]
    G --> H[Cosine similarity<br/>top-K search]
    F --> H
    H --> I[Merge adjacent chunks<br/>+ build prompt]
    I --> J[Gemini, streamed]
    J --> K[Answer + citations]
```

Indexing (top row) happens once per repo, in the background, with live status
(`pending → cloning → parsing → chunking → embedding → ready`). Asking a question (bottom
row) happens per query, streamed token-by-token over SSE.

## Example

Asked against [`karpathy/micrograd`](https://github.com/karpathy/micrograd):

> **Q: What does the `Value` class do?**
>
> Based on `micrograd/engine.py`, the `Value` class represents a scalar value and forms the
> core of the autograd (automatic differentiation) engine.
>
> 1. **Stores Data and Gradients** — holds `self.data` and `self.grad`, plus DAG metadata
>    (`_prev`, `_op`, `_backward`) for building the computation graph.
> 2. **Overloads Mathematical Operations** — `+`, `*`, `**`, `-`, `/`, and `relu()`; each
>    creates a new `Value` node with a localized `_backward` closure for the chain rule.
> 3. **Performs Reverse-Mode Autodiff (`backward`)** — topologically sorts the graph, sets
>    the root gradient to `1`, then walks it in reverse applying each node's `_backward()`.
>
> 📎 `micrograd/engine.py` (lines 1-94) · `micrograd/nn.py` (lines 1-50) · `README.md`

Every claim above is grounded in an actual retrieved chunk of that repo — nothing here is
generic LLM knowledge about autograd engines in the abstract.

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

*(Why native, not Docker: Postgres runs as a native Homebrew install, not a container. A
containerized backend can't reach `localhost` on the host without extra Docker networking
and loosened Postgres auth config — avoided entirely by just running the backend on the
host directly.)*

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Runs at `http://localhost:5173` (or the next free port — CORS accepts any `localhost`
port, so it doesn't matter which). Docker also works: `docker compose up --build frontend`.

## Repository layout

```
backend/
  app/
    services/          git clone, parsing, chunking, embeddings, retrieval, chat
    routers/            /api/repositories, /api/repositories/{id}/chat
    indexing_pipeline.py orchestrates the full pipeline as a background job
  init.sql              Postgres schema (repositories, code_chunks + pgvector)
  scripts/               ingestion smoke test (no DB/embeddings, fast dev loop)
frontend/
  src/pages/            HomePage (submit), RepoPage (status + chat)
  src/components/        RepoForm, ChatWindow, MessageBubble, CitationList
PLAN.md                  phased build plan, decisions, verification log
```

## Deliberately out of scope (for now)

No auth/accounts, no cross-session conversation history, no tree-sitter/AST-aware
chunking (line-window chunking instead), no Celery/Redis job queue (FastAPI
`BackgroundTasks` instead), no hybrid search/reranking, no WebSockets (plain HTTP
streaming instead). Each of these was a conscious scope cut for an MVP, not an oversight —
see `PLAN.md` for the reasoning behind each one.

**Known limits**: public repositories only (no GitHub auth for private repos); capped at
500 chunks per repository; single embedding-provider (Gemini) with no fallback; a repo
with unusually large individual files (dense HTML/text dumps rather than typical source
code) indexes much slower on a free-tier API key, since large chunks mean fewer fit per
request batch before hitting rate limits.
