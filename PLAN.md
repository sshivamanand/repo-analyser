# CodeLens AI — Build Plan

MVP RAG app: paste a GitHub repo URL, index it, ask questions, get cited answers.
Stack: FastAPI + Postgres/pgvector + Gemini (chat + embeddings) + React/Vite frontend.
No auth/accounts. No Celery/Redis. No tree-sitter — line-window chunking. Chat over
plain HTTP streaming (SSE) + CORS, no WebSockets.

**Architecture update (post-Phase 2)**: Postgres runs as your native Homebrew install
(`localhost:5432`, `codelens` db/role, pgvector already available there) instead of a
Docker container — reuses what you already had running. The backend now runs **natively**
too (`backend/.venv`), because a containerized backend can't reach `localhost` on the host
without extra Docker networking + Postgres auth config (`host.docker.internal` +
`pg_hba.conf` changes) — avoided entirely by just running the backend on the host directly.
Only the **frontend** stays in `docker-compose.yml` (its API calls happen from the browser,
which already has normal host access, so containerizing it has no such issue).

Work is split into phases. Each phase should be verifiably working before moving to the next.

## Phase 1 — Scaffold (current)
- `docker-compose.yml`, `.env.example`, `init.sql` (pgvector extension + schema)
- Backend: FastAPI skeleton with `/health`, config/db setup, CORS
- Frontend: Vite + React skeleton (blank page, dev server running)
- **Verify**: `docker compose up --build` brings up postgres, backend, frontend cleanly; `curl localhost:8000/health` returns `{"status": "ok"}`; frontend loads in browser. (Originally verified with a Dockerized Postgres — schema/init.sql since re-applied to the native Postgres per the architecture update above.)

## Phase 2 — Ingestion pipeline
- `git_service` (shallow clone to temp dir), `parser_service` (ignore rules + file walk), `chunking_service` (line-window chunking)
- **Verify**: run against a small public repo, print/count chunks produced (no DB/embeddings yet).

## Phase 3 — Embeddings + storage
- `embedding_service` (Gemini embeddings, batching/retry), `models.py` (Repository, CodeChunk), `indexing_pipeline` orchestrator wired to `BackgroundTasks`, status transitions (`pending → cloning → parsing → chunking → embedding → ready/failed`)
- **Verify**: `POST /api/repositories` on a real repo, poll `GET /api/repositories/{id}` until `ready`, spot-check `code_chunks.embedding` populated via `psql`.

## Phase 4 — Retrieval + chat endpoint
- `retrieval_service` (pgvector cosine top-K + neighbor merge), `context_service` (prompt builder w/ char budget), `chat_service` (Gemini streaming + citations), `POST /api/repositories/{id}/chat` SSE endpoint
- **Verify**: `curl`/httpie a question against an indexed repo, confirm streamed tokens + trailing citations event with real file paths/line ranges.

## Phase 5 — React frontend
- `HomePage` (repo URL form), `RepoPage` (status polling → chat UI), `ChatWindow`/`MessageBubble`/`CitationList`, streaming fetch client
- **Verify**: full flow in the browser — submit a repo, watch status progress, ask a question, see streamed answer + citation pills.

## Phase 6 — Polish
- Error handling for invalid/private/huge repos and timeouts, `README.md` with setup/run instructions + Future Work list, full end-to-end run with a real public repo

## Explicit simplifications (deferred, not building now)
No auth/OAuth/teams, no cross-session conversation history, no tree-sitter/AST chunking, no
Celery/Redis queue, no hybrid search/reranking, no diagrams/dependency graphs/code
review/bug detection/README generation/multi-repo/multi-provider switching.

---
**Status**: Phases 1, 2, 3, 4 & 5 done and verified.
- Phase 1: `docker compose up --build` → postgres healthy, `GET /health` → 200, frontend renders at :5173. (Re-verified after the native-Postgres switch: schema/`init.sql` re-applied to native Postgres, native backend `GET /health` → 200.)
- Phase 2: `backend/scripts/smoke_test_ingestion.py` → cloned `github.com/karpathy/micrograd`, 5 source files walked (ignore-rules correctly skipped `.git`/`LICENSE`), 10 line-window chunks produced with correct file/line metadata. Reproducibility + temp-dir cleanup double-checked.
- Phase 3: `POST /api/repositories` against `github.com/karpathy/micrograd` (real API call, not the smoke test) → polled to `status: ready`, `code_chunks` has 10/10 rows with non-null `vector(768)` embeddings. Note: `text-embedding-004` (the model named in the original plan) is gone/unavailable for this key — fixed to `gemini-embedding-001` with `output_dimensionality=768` (that model's native output is 3072-dim; Gemini's newer embedding models support truncating via this param, which happens to line up exactly with the schema's `vector(768)` column).
- Phase 4: `POST /api/repositories/{id}/chat` against the already-indexed micrograd repo → real streamed answer from Gemini (accurately explained the `Value` autograd class) + a trailing `citations` event with correct file paths/line ranges. 404 (unknown repo) and 409 (repo not `ready`, caught mid-`cloning`) error paths both verified too. Note: `gemini-2.5-flash` (the model named in the original plan) came back "no longer available to new users" on this key — switched to the `gemini-flash-latest` alias, which Google keeps pointed at their current recommended flash model (avoids re-hitting this same class of drift later).
- Phase 5: `HomePage` → `RepoPage` → chat, all tested live in a real browser (not just curl): submitted a repo, watched status progress through all 5 stages, asked "What does the Value class do?" and watched the answer stream in token-by-token with correct citation pills at the end. Also verified both error paths in the UI: an invalid URL shows the backend's 400 message inline on the form, and a nonexistent repo correctly lands on the "Indexing failed" screen with a "Try another repo" link back home. Zero console errors throughout. Known rough edge (left for Phase 6): the failed-repo error message is the raw GitPython/git stderr dump, not a friendly message.

Git: repo initialized, `origin` → `github.com/sshivamanand/repo-analyser` (private). `main` and `develop` both pushed. Work happens on `develop`, 2-3 commits per phase.
