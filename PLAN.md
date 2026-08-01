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
**Status**: All 6 phases done and verified. MVP complete.
- Phase 1: `docker compose up --build` → postgres healthy, `GET /health` → 200, frontend renders at :5173. (Re-verified after the native-Postgres switch: schema/`init.sql` re-applied to native Postgres, native backend `GET /health` → 200.)
- Phase 2: `backend/scripts/smoke_test_ingestion.py` → cloned `github.com/karpathy/micrograd`, 5 source files walked (ignore-rules correctly skipped `.git`/`LICENSE`), 10 line-window chunks produced with correct file/line metadata. Reproducibility + temp-dir cleanup double-checked.
- Phase 3: `POST /api/repositories` against `github.com/karpathy/micrograd` (real API call, not the smoke test) → polled to `status: ready`, `code_chunks` has 10/10 rows with non-null `vector(768)` embeddings. Note: `text-embedding-004` (the model named in the original plan) is gone/unavailable for this key — fixed to `gemini-embedding-001` with `output_dimensionality=768` (that model's native output is 3072-dim; Gemini's newer embedding models support truncating via this param, which happens to line up exactly with the schema's `vector(768)` column).
- Phase 4: `POST /api/repositories/{id}/chat` against the already-indexed micrograd repo → real streamed answer from Gemini (accurately explained the `Value` autograd class) + a trailing `citations` event with correct file paths/line ranges. 404 (unknown repo) and 409 (repo not `ready`, caught mid-`cloning`) error paths both verified too. Note: `gemini-2.5-flash` (the model named in the original plan) came back "no longer available to new users" on this key — switched to the `gemini-flash-latest` alias, which Google keeps pointed at their current recommended flash model (avoids re-hitting this same class of drift later).
- Phase 5: `HomePage` → `RepoPage` → chat, all tested live in a real browser (not just curl): submitted a repo, watched status progress through all 5 stages, asked "What does the Value class do?" and watched the answer stream in token-by-token with correct citation pills at the end. Also verified both error paths in the UI: an invalid URL shows the backend's 400 message inline on the form, and a nonexistent repo correctly lands on the "Indexing failed" screen with a "Try another repo" link back home. Zero console errors throughout.
- Phase 6: every fix below was found and verified by actually running the app against real repos, not by inspection.
  - **CORS port-drift**: a second `npm run dev` instance landing on `:5174` silently broke every request via CORS; switched to `allow_origin_regex` accepting any localhost port. Verified both `:5173` and `:5174` preflight correctly.
  - **Rate-limit + size-aware embedding batching**: a real repo (`Sem_6_combined`, 318 chunks of unusually large HTML notes, ~3,000 chars/chunk) failed twice under the original fixed-50-item batching + fixed-20s backoff. Fixed with a total-character batch budget (20,000) alongside the item cap, plus progressive backoff (`base * attempt`, capped at 75s). Same repo then succeeded end-to-end: 318/318 chunks embedded.
  - **Chat generation retries**: `gemini-flash-latest` returned a live `503 UNAVAILABLE` with zero retry logic in place; added a retry specifically around obtaining the first stream chunk (where the lazy `generate_content_stream()` call actually hits the network). Same failing request succeeded on retry with a full, accurate, cited answer.
  - **Friendly clone errors + private-repo fast-fail**: raw GitPython stderr dumps replaced with plain-English messages; `GIT_TERMINAL_PROMPT=0` + `kill_after_timeout=60` stop a private-repo clone from hanging forever on a credential prompt that will never come.
  - **Repo-size cap**: indexing now fails fast (>500 chunks) instead of grinding through an oversized repo first.
  - **Ignore-rule gap**: `package-lock.json` (doesn't end in `.lock`) was slipping through and generating pure noise - added a filename-based ignore list.
  - **Markdown rendering**: assistant answers render via `react-markdown` + Tailwind typography instead of showing literal `##`/`**`/backtick syntax.
  - **README overhaul**: architecture diagram (mermaid), a real verified Q&A example, corrected model names, updated setup steps, explicit "deliberately out of scope" + "known limits" sections.

Git: repo initialized, `origin` → `github.com/sshivamanand/repo-analyser` (private). `main` and `develop` both pushed. Work happens on `develop`, 2-3 commits per phase.
