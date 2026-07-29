import time

from google import genai
from google.genai import types

from app.config import settings

_client: genai.Client | None = None

_BATCH_SIZE = 50
_MAX_RETRIES = 4


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _embed_batch(texts: list[str]) -> list[list[float]]:
    client = _get_client()
    last_exc: Exception | None = None

    for attempt in range(_MAX_RETRIES):
        try:
            response = client.models.embed_content(
                model=settings.embedding_model,
                contents=texts,
                config=types.EmbedContentConfig(output_dimensionality=settings.embedding_dim),
            )
            return [embedding.values for embedding in response.embeddings]
        except Exception as exc:  # noqa: BLE001 - retry on any transient API error
            last_exc = exc
            time.sleep(2**attempt)

    raise RuntimeError(f"Embedding request failed after {_MAX_RETRIES} attempts") from last_exc


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts in batches, preserving order."""
    embeddings: list[list[float]] = []
    for i in range(0, len(texts), _BATCH_SIZE):
        batch = texts[i : i + _BATCH_SIZE]
        embeddings.extend(_embed_batch(batch))
    return embeddings


def embed_query(text: str) -> list[float]:
    return _embed_batch([text])[0]
