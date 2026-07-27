"""Phase 2 smoke test: clone -> parse -> chunk a repo, no DB/embeddings involved.

Usage (inside the backend container or a venv with requirements installed):
    python -m scripts.smoke_test_ingestion https://github.com/karpathy/micrograd
"""

import sys

from app.services.chunking_service import chunk_files
from app.services.git_service import clone_repo
from app.services.parser_service import walk_source_files


def main(url: str) -> None:
    print(f"Cloning {url} ...")
    with clone_repo(url) as repo_dir:
        source_files = walk_source_files(repo_dir)
        print(f"Included {len(source_files)} source files:")
        for f in source_files:
            print(f"  - {f.path} ({f.language}, {len(f.text.splitlines())} lines)")

        chunks = chunk_files(source_files)
        print(f"\nProduced {len(chunks)} chunks total.\n")

        print("Sample chunk:")
        sample = chunks[len(chunks) // 2]
        print(f"  file: {sample.file_path}")
        print(f"  lines: {sample.start_line}-{sample.end_line}")
        print("  text:")
        for line in sample.chunk_text.splitlines()[:8]:
            print(f"    {line}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "https://github.com/karpathy/micrograd")
