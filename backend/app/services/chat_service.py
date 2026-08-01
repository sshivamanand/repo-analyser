import json
import time
import uuid
from collections.abc import Iterator

from google import genai
from sqlalchemy.orm import Session

from app.config import settings
from app.services.context_service import build_prompt
from app.services.retrieval_service import retrieve_relevant_chunks

_client: genai.Client | None = None

_MAX_GENERATION_RETRIES = 3
_GENERATION_RETRY_WAIT_SECONDS = 5


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _sse(event_type: str, data) -> str:
    return f"data: {json.dumps({'type': event_type, 'data': data})}\n\n"


def _start_stream(client: genai.Client, prompt: str):
    """Retry just the "get the first chunk" step, since that's where the actual HTTP
    request happens (generate_content_stream itself is lazy) and where transient errors
    like 503 UNAVAILABLE show up. Once streaming has started, a failure is surfaced as an
    error event rather than retried - resuming mid-stream risks duplicating content."""
    last_exc: Exception | None = None

    for attempt in range(_MAX_GENERATION_RETRIES):
        try:
            stream_iter = iter(client.models.generate_content_stream(model=settings.chat_model, contents=prompt))
            first_event = next(stream_iter, None)
            return stream_iter, first_event
        except Exception as exc:  # noqa: BLE001 - retry on any transient API error
            last_exc = exc
            time.sleep(_GENERATION_RETRY_WAIT_SECONDS)

    raise RuntimeError(f"Generation failed after {_MAX_GENERATION_RETRIES} attempts") from last_exc


def stream_chat_response(db: Session, repository_id: uuid.UUID, question: str) -> Iterator[str]:
    chunks = retrieve_relevant_chunks(db, repository_id, question)

    if not chunks:
        yield _sse("token", "I couldn't find any relevant code for that question in this repository.")
        yield _sse("citations", [])
        return

    prompt = build_prompt(chunks, question)
    client = _get_client()

    try:
        stream_iter, first_event = _start_stream(client, prompt)
        if first_event is not None and first_event.text:
            yield _sse("token", first_event.text)
        for event in stream_iter:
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
