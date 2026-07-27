import uuid
from datetime import datetime

from pydantic import BaseModel


class RepositoryCreateRequest(BaseModel):
    url: str


class RepositoryResponse(BaseModel):
    id: uuid.UUID
    url: str
    status: str
    error_message: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    question: str
