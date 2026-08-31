"""Retrieval eval: a small hand-labeled Q&A set, checking whether top-K retrieval
actually surfaces the file that answers each question - not just "did indexing work,"
but "is retrieval finding the right code."

Two eval sets are included: "micrograd" (github.com/karpathy/micrograd, 5 files) and
"doglens" (a larger ~21-file repo) - micrograd alone isn't very discriminating, since it
has so few chunks that top_k=8 returns most of the repo regardless of the question.

Usage:
    python -m scripts.eval_retrieval <repository_id> [micrograd|doglens]
"""

import sys
import uuid

from app.db import get_connection
from app.services.retrieval_service import retrieve_relevant_chunks

EVAL_SETS: dict[str, list[tuple[str, str]]] = {
    "micrograd": [
        ("What does the Value class do?", "micrograd/engine.py"),
        ("How does backward() perform backpropagation?", "micrograd/engine.py"),
        ("How is the gradient for multiplication computed?", "micrograd/engine.py"),
        ("What does the relu activation function do here?", "micrograd/engine.py"),
        ("What does the Neuron class do?", "micrograd/nn.py"),
        ("What is the MLP class and how are layers stacked?", "micrograd/nn.py"),
        ("What does the Module base class provide to its subclasses?", "micrograd/nn.py"),
        ("How are the unit tests structured in this project?", "test/test_engine.py"),
        ("What library is used to cross-check gradients in the tests?", "test/test_engine.py"),
        ("What are this package's dependencies for installation?", "setup.py"),
    ],
    "doglens": [
        ("How does the frontend send the uploaded image to the backend?", "frontend/src/components/Predict.jsx"),
        ("What does the Landing page component render?", "frontend/src/components/Landing.jsx"),
        ("What FastAPI routes does the backend expose?", "backend/app.py"),
        ("How is the image preprocessed before running the model?", "backend/preprocessing.py"),
        ("What Pydantic schemas are defined for the API?", "backend/schemas.py"),
        ("How is the dog breed model loaded and used for prediction?", "backend/model.py"),
        ("Where does the human-readable breed description data come from?", "backend/breed_info.py"),
        ("What build tool and frontend dependencies does this project use?", "frontend/package.json"),
        ("What is the top-level entry point of the React app?", "frontend/src/main.jsx"),
        ("What routes does the React app define?", "frontend/src/App.jsx"),
    ],
}


def main(repository_id: str, eval_set_name: str) -> None:
    eval_set = EVAL_SETS[eval_set_name]
    db = get_connection()
    repo_uuid = uuid.UUID(repository_id)
    hits = 0

    for question, expected_file in eval_set:
        chunks = retrieve_relevant_chunks(db, repo_uuid, question)
        retrieved_files = sorted({c.file_path for c in chunks})
        hit = expected_file in retrieved_files
        hits += hit
        print(f"[{'PASS' if hit else 'FAIL'}] {question!r}")
        print(f"       expected: {expected_file}")
        print(f"       got:      {retrieved_files}")

    total = len(eval_set)
    print(f"\n{hits}/{total} = {hits / total:.0%} top-K file retrieval accuracy ({eval_set_name})")
    db.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.eval_retrieval <repository_id> [micrograd|doglens]")
        sys.exit(1)
    name = sys.argv[2] if len(sys.argv) > 2 else "micrograd"
    main(sys.argv[1], name)
