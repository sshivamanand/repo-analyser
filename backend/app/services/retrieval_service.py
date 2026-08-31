import uuid
from dataclasses import dataclass

from psycopg import Connection

from app.config import settings
from app.db import vector_literal
from app.services.embedding_service import embed_query


@dataclass
class RetrievedChunk:
    file_path: str
    chunk_text: str
    start_line: int
    end_line: int


def _merge_adjacent(chunks: list[dict]) -> list[RetrievedChunk]:
    """Merge chunks from the same file whose line ranges touch/overlap, to cut redundancy."""
    by_file: dict[str, list[dict]] = {}
    for chunk in chunks:
        by_file.setdefault(chunk["file_path"], []).append(chunk)

    merged: list[RetrievedChunk] = []
    for file_path, file_chunks in by_file.items():
        file_chunks.sort(key=lambda c: c["start_line"])
        current: RetrievedChunk | None = None

        for chunk in file_chunks:
            if current is not None and chunk["start_line"] <= current.end_line + 1:
                if chunk["end_line"] > current.end_line:
                    extra_lines = chunk["chunk_text"].splitlines()[
                        max(0, current.end_line - chunk["start_line"] + 1) :
                    ]
                    current.chunk_text += "\n" + "\n".join(extra_lines)
                    current.end_line = chunk["end_line"]
            else:
                if current is not None:
                    merged.append(current)
                current = RetrievedChunk(
                    file_path=file_path,
                    chunk_text=chunk["chunk_text"],
                    start_line=chunk["start_line"],
                    end_line=chunk["end_line"],
                )

        if current is not None:
            merged.append(current)

    return merged


def retrieve_relevant_chunks(db: Connection, repository_id: uuid.UUID, question: str) -> list[RetrievedChunk]:
    query_embedding = embed_query(question)

    with db.cursor() as cur:
        cur.execute(
            """
            SELECT file_path, chunk_text, start_line, end_line
            FROM code_chunks
            WHERE repository_id = %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (repository_id, vector_literal(query_embedding), settings.retrieval_top_k),
        )
        rows = cur.fetchall()

    return _merge_adjacent(rows)
