from dataclasses import dataclass

from app.config import settings
from app.services.parser_service import SourceFile


@dataclass
class Chunk:
    file_path: str
    language: str | None
    chunk_text: str
    start_line: int
    end_line: int


def split_into_chunks(source_file: SourceFile) -> list[Chunk]:
    """Split a file's text into overlapping line-number windows."""
    lines = source_file.text.splitlines()
    window = settings.chunk_lines
    overlap = settings.chunk_overlap_lines
    step = max(window - overlap, 1)

    chunks: list[Chunk] = []
    for start in range(0, len(lines), step):
        end = min(start + window, len(lines))
        text = "\n".join(lines[start:end])
        if text.strip():
            chunks.append(
                Chunk(
                    file_path=source_file.path,
                    language=source_file.language,
                    chunk_text=text,
                    start_line=start + 1,
                    end_line=end,
                )
            )
        if end == len(lines):
            break

    return chunks


def chunk_files(source_files: list[SourceFile]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for source_file in source_files:
        chunks.extend(split_into_chunks(source_file))
    return chunks
