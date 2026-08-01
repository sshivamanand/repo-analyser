import time

from google import genai
from google.genai import errors, types

from app.config import settings

_client: genai.Client | None = None

_BATCH_SIZE = 50
_BATCH_CHAR_BUDGET = 20_000  # cap total batch size too, not just item count - a handful of
# large chunks (e.g. dense HTML/notes files) can blow past a per-request token limit long
# before hitting the 50-item cap
_MAX_RETRIES = 5
_RATE_LIMIT_BASE_WAIT_SECONDS = 15
_RATE_LIMIT_MAX_WAIT_SECONDS = 75
_INTER_BATCH_DELAY_SECONDS = 3


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _is_rate_limited(exc: Exception) -> bool:
    return isinstance(exc, errors.APIError) and exc.code == 429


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
            # A 429 is a per-minute quota, not a blip - short exponential backoff won't
            # outlast it, and a *fixed* wait can keep landing in the same still-active
            # window on repeated hits. Back off progressively instead, capped so a single
            # batch can't stall the whole run for minutes.
            if _is_rate_limited(exc):
                wait = min(_RATE_LIMIT_BASE_WAIT_SECONDS * (attempt + 1), _RATE_LIMIT_MAX_WAIT_SECONDS)
            else:
                wait = 2**attempt
            time.sleep(wait)

    raise RuntimeError(f"Embedding request failed after {_MAX_RETRIES} attempts") from last_exc


def _make_batches(texts: list[str]) -> list[list[str]]:
    """Group texts into batches respecting both an item-count cap and a total-char budget."""
    batches: list[list[str]] = []
    current: list[str] = []
    current_chars = 0

    for text in texts:
        would_overflow = current and (len(current) >= _BATCH_SIZE or current_chars + len(text) > _BATCH_CHAR_BUDGET)
        if would_overflow:
            batches.append(current)
            current, current_chars = [], 0
        current.append(text)
        current_chars += len(text)

    if current:
        batches.append(current)

    return batches


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts in batches, preserving order."""
    embeddings: list[list[float]] = []
    batches = _make_batches(texts)
    for i, batch in enumerate(batches):
        embeddings.extend(_embed_batch(batch))
        if i < len(batches) - 1:
            time.sleep(_INTER_BATCH_DELAY_SECONDS)  # spread bursts out to avoid tripping the limit at all
    return embeddings


def embed_query(text: str) -> list[float]:
    return _embed_batch([text])[0]
