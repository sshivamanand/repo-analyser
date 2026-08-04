from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://codelens:codelens@localhost:5432/codelens"
    gemini_api_key: str = ""
    frontend_origin: str = "http://localhost:5173"

    embedding_model: str = "gemini-embedding-001"
    embedding_dim: int = 768
    chat_model: str = "gemini-flash-latest"

    chunk_lines: int = 50
    chunk_overlap_lines: int = 10
    max_file_size_bytes: int = 500_000
    max_chunks_per_repo: int = 500

    retrieval_top_k: int = 8
    context_char_budget: int = 12_000

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
