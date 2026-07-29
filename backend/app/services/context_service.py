from app.config import settings
from app.services.retrieval_service import RetrievedChunk

SYSTEM_PROMPT = """You are CodeLens AI, an assistant that explains a specific GitHub repository \
to developers. Answer the user's question using ONLY the code excerpts provided below. \
If the excerpts don't contain enough information to answer, say so instead of guessing. \
Reference file paths when relevant."""


def build_prompt(chunks: list[RetrievedChunk], question: str) -> str:
    context_parts: list[str] = []
    used_chars = 0

    for chunk in chunks:
        header = f"### {chunk.file_path} (lines {chunk.start_line}-{chunk.end_line})"
        block = f"{header}\n```\n{chunk.chunk_text}\n```"
        if used_chars + len(block) > settings.context_char_budget:
            break
        context_parts.append(block)
        used_chars += len(block)

    context = "\n\n".join(context_parts)

    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"--- CODE CONTEXT ---\n{context}\n--- END CODE CONTEXT ---\n\n"
        f"Question: {question}"
    )
