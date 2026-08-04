from app.models import CodeChunk
from app.services.retrieval_service import _merge_adjacent


def _chunk(file_path: str, start: int, end: int, text: str) -> CodeChunk:
    return CodeChunk(file_path=file_path, start_line=start, end_line=end, chunk_text=text)


def test_merges_overlapping_chunks_from_the_same_file():
    chunks = [
        _chunk("a.py", 1, 50, "\n".join(f"line{i}" for i in range(1, 51))),
        _chunk("a.py", 41, 90, "\n".join(f"line{i}" for i in range(41, 91))),
    ]

    merged = _merge_adjacent(chunks)

    assert len(merged) == 1
    assert merged[0].start_line == 1
    assert merged[0].end_line == 90
    assert "line1" in merged[0].chunk_text
    assert "line90" in merged[0].chunk_text
    assert merged[0].chunk_text.count("line50") == 1  # not duplicated in the overlap region


def test_merges_directly_adjacent_chunks():
    chunks = [
        _chunk("a.py", 1, 10, "x" * 10),
        _chunk("a.py", 11, 20, "y" * 10),
    ]

    merged = _merge_adjacent(chunks)

    assert len(merged) == 1
    assert (merged[0].start_line, merged[0].end_line) == (1, 20)


def test_does_not_merge_non_adjacent_chunks_from_the_same_file():
    chunks = [
        _chunk("a.py", 1, 10, "x" * 10),
        _chunk("a.py", 50, 60, "y" * 10),
    ]

    merged = _merge_adjacent(chunks)

    assert len(merged) == 2


def test_does_not_merge_chunks_from_different_files():
    chunks = [
        _chunk("a.py", 1, 50, "x" * 50),
        _chunk("b.py", 1, 50, "y" * 50),
    ]

    merged = _merge_adjacent(chunks)

    assert {m.file_path for m in merged} == {"a.py", "b.py"}
    assert len(merged) == 2


def test_merge_is_order_independent_within_a_file():
    chunks = [
        _chunk("a.py", 41, 90, "\n".join(f"line{i}" for i in range(41, 91))),
        _chunk("a.py", 1, 50, "\n".join(f"line{i}" for i in range(1, 51))),
    ]

    merged = _merge_adjacent(chunks)

    assert len(merged) == 1
    assert (merged[0].start_line, merged[0].end_line) == (1, 90)
