import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from psycopg import Connection

from app.db import get_db
from app.schemas import ChatRequest
from app.services.chat_service import stream_chat_response

router = APIRouter(prefix="/api/repositories", tags=["chat"])


@router.post("/{repository_id}/chat")
def chat(repository_id: uuid.UUID, payload: ChatRequest, db: Connection = Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("SELECT status FROM repositories WHERE id = %s", (repository_id,))
        row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Repository not found.")
    if row["status"] != "ready":
        raise HTTPException(status_code=409, detail=f"Repository is not ready yet (status: {row['status']}).")

    return StreamingResponse(
        stream_chat_response(db, repository_id, payload.question),
        media_type="text/event-stream",
    )
