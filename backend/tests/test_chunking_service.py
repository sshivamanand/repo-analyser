from app.services.chunking_service import split_into_chunks
from app.services.parser_service import SourceFile


def _file(text: str, path: str = "example.py") -> SourceFile:
    return SourceFile(path=path, language="python", text=text)


def test_short_file_produces_one_chunk():
    text = "\n".join(f"line {i}" for i in range(10))
    chunks = split_into_chunks(_file(text))

    assert len(chunks) == 1
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 10
    assert chunks[0].chunk_text == text


def test_empty_file_produces_no_chunks():
    assert split_into_chunks(_file("")) == []
    assert split_into_chunks(_file("   \n\n   ")) == []


def test_long_file_splits_with_overlap():
    # 120 lines, chunk_lines=50, chunk_overlap_lines=10 -> step=40
    text = "\n".join(f"line {i}" for i in range(1, 121))
    chunks = split_into_chunks(_file(text))

    assert [(c.start_line, c.end_line) for c in chunks] == [
        (1, 50),
        (41, 90),
        (81, 120),
    ]


def test_chunk_boundaries_dont_skip_or_duplicate_the_last_line():
    text = "\n".join(f"line {i}" for i in range(1, 61))  # 60 lines
    chunks = split_into_chunks(_file(text))

    assert chunks[-1].end_line == 60
    last_line_in_text = chunks[-1].chunk_text.splitlines()[-1]
    assert last_line_in_text == "line 60"


def test_chunk_carries_file_path_and_language():
    chunks = split_into_chunks(_file("a\nb\nc", path="app/main.py"))
    assert chunks[0].file_path == "app/main.py"
    assert chunks[0].language == "python"
