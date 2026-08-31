import psycopg
from psycopg.rows import dict_row

from app.config import settings


def get_connection() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, row_factory=dict_row)


def get_db():
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def vector_literal(values: list[float]) -> str:
    """pgvector's text input format (e.g. "[0.1,0.2,0.3]") - cast with ::vector in SQL."""
    return "[" + ",".join(str(v) for v in values) + "]"
