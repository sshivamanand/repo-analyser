import json
import uuid
from collections.abc import Iterator

from google import genai
from sqlalchemy.orm import Session

from app.config import settings
from app.services.context_service import build_prompt
from app.services.retrieval_service import retrieve_relevant_chunks

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _sse(event_type: str, data) -> str:
    return f"data: {json.dumps({'type': event_type, 'data': data})}\n\n"


def stream_chat_response(db: Session, repository_id: uuid.UUID, question: str) -> Iterator[str]:
    chunks = retrieve_relevant_chunks(db, repository_id, question)

    if not chunks:
        yield _sse("token", "I couldn't find any relevant code for that question in this repository.")
        yield _sse("citations", [])
        return

    prompt = build_prompt(chunks, question)
    client = _get_client()

    try:
        for event in client.models.generate_content_stream(model=settings.chat_model, contents=prompt):
            if event.text:
                yield _sse("token", event.text)
    except Exception as exc:  # noqa: BLE001 - surface generation failures to the client
        yield _sse("error", f"Generation failed: {exc}")
        return

    citations = [
        {"file_path": chunk.file_path, "start_line": chunk.start_line, "end_line": chunk.end_line}
        for chunk in chunks
    ]
    yield _sse("citations", citations)
