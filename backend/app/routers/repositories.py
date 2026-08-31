import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from psycopg import Connection

from app.db import get_db
from app.indexing_pipeline import run_indexing
from app.schemas import RepositoryCreateRequest, RepositoryResponse

router = APIRouter(prefix="/api/repositories", tags=["repositories"])


@router.post("", response_model=RepositoryResponse)
def create_repository(
    payload: RepositoryCreateRequest,
    background_tasks: BackgroundTasks,
    db: Connection = Depends(get_db),
):
    url = payload.url.strip()
    if not url.startswith(("https://github.com/", "git@github.com:")):
        raise HTTPException(status_code=400, detail="Please provide a valid GitHub repository URL.")

    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO repositories (url, status)
            VALUES (%s, 'pending')
            RETURNING id, url, status, error_message, created_at
            """,
            (url,),
        )
        row = cur.fetchone()
    db.commit()

    background_tasks.add_task(run_indexing, row["id"], url)

    return RepositoryResponse(**row)


@router.get("", response_model=list[RepositoryResponse])
def list_repositories(db: Connection = Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("SELECT id, url, status, error_message, created_at FROM repositories ORDER BY created_at DESC")
        rows = cur.fetchall()
    return [RepositoryResponse(**row) for row in rows]


@router.get("/{repository_id}", response_model=RepositoryResponse)
def get_repository(repository_id: uuid.UUID, db: Connection = Depends(get_db)):
    with db.cursor() as cur:
        cur.execute(
            "SELECT id, url, status, error_message, created_at FROM repositories WHERE id = %s",
            (repository_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return RepositoryResponse(**row)
