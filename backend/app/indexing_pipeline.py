import uuid

from app.config import settings
from app.db import SessionLocal
from app.models import CodeChunk, Repository
from app.services.chunking_service import chunk_files
from app.services.embedding_service import embed_texts
from app.services.git_service import CloneError, clone_repo
from app.services.parser_service import walk_source_files


def _set_status(db, repository_id: uuid.UUID, status: str, error_message: str | None = None) -> None:
    repo = db.get(Repository, repository_id)
    if repo is None:
        return
    repo.status = status
    repo.error_message = error_message
    db.commit()


def run_indexing(repository_id: uuid.UUID, url: str) -> None:
    """Clone -> parse -> chunk -> embed -> store. Runs as a FastAPI BackgroundTask."""
    db = SessionLocal()
    try:
        _set_status(db, repository_id, "cloning")
        with clone_repo(url) as repo_dir:
            _set_status(db, repository_id, "parsing")
            source_files = walk_source_files(repo_dir)

            _set_status(db, repository_id, "chunking")
            chunks = chunk_files(source_files)

            if not chunks:
                _set_status(db, repository_id, "failed", "No indexable source files found in this repository.")
                return

            if len(chunks) > settings.max_chunks_per_repo:
                _set_status(
                    db,
                    repository_id,
                    "failed",
                    f"This repository is too large for this tool right now ({len(chunks)} chunks, "
                    f"limit is {settings.max_chunks_per_repo}). Try a smaller repository.",
                )
                return

            _set_status(db, repository_id, "embedding")
            embeddings = embed_texts([chunk.chunk_text for chunk in chunks])

            for chunk, embedding in zip(chunks, embeddings):
                db.add(
                    CodeChunk(
                        repository_id=repository_id,
                        file_path=chunk.file_path,
                        language=chunk.language,
                        chunk_text=chunk.chunk_text,
                        start_line=chunk.start_line,
                        end_line=chunk.end_line,
                        embedding=embedding,
                    )
                )
            db.commit()

        _set_status(db, repository_id, "ready")
    except CloneError as exc:
        _set_status(db, repository_id, "failed", str(exc))
    except Exception as exc:  # noqa: BLE001 - surface any pipeline failure to the user
        _set_status(db, repository_id, "failed", f"Indexing failed: {exc}")
    finally:
        db.close()
