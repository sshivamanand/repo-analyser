import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Repository
from app.schemas import ChatRequest
from app.services.chat_service import stream_chat_response

router = APIRouter(prefix="/api/repositories", tags=["chat"])


@router.post("/{repository_id}/chat")
def chat(repository_id: uuid.UUID, payload: ChatRequest, db: Session = Depends(get_db)):
    repo = db.get(Repository, repository_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="Repository not found.")
    if repo.status != "ready":
        raise HTTPException(status_code=409, detail=f"Repository is not ready yet (status: {repo.status}).")

    return StreamingResponse(
        stream_chat_response(db, repository_id, payload.question),
        media_type="text/event-stream",
    )
