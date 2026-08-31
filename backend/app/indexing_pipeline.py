import uuid

from app.config import settings
from app.db import get_connection, vector_literal
from app.services.chunking_service import chunk_files
from app.services.embedding_service import embed_texts
from app.services.git_service import CloneError, clone_repo
from app.services.parser_service import walk_source_files


def _set_status(db, repository_id: uuid.UUID, status: str, error_message: str | None = None) -> None:
    with db.cursor() as cur:
        cur.execute(
            "UPDATE repositories SET status = %s, error_message = %s WHERE id = %s",
            (status, error_message, repository_id),
        )
    db.commit()


def run_indexing(repository_id: uuid.UUID, url: str) -> None:
    """Clone -> parse -> chunk -> embed -> store. Runs as a FastAPI BackgroundTask."""
    db = get_connection()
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

            with db.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO code_chunks
                        (repository_id, file_path, language, chunk_text, start_line, end_line, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s::vector)
                    """,
                    [
                        (
                            repository_id,
                            chunk.file_path,
                            chunk.language,
                            chunk.chunk_text,
                            chunk.start_line,
                            chunk.end_line,
                            vector_literal(embedding),
                        )
                        for chunk, embedding in zip(chunks, embeddings)
                    ],
                )
            db.commit()

        _set_status(db, repository_id, "ready")
    except CloneError as exc:
        _set_status(db, repository_id, "failed", str(exc))
    except Exception as exc:  # noqa: BLE001 - surface any pipeline failure to the user
        _set_status(db, repository_id, "failed", f"Indexing failed: {exc}")
    finally:
        db.close()
