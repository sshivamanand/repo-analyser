import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.indexing_pipeline import run_indexing
from app.models import Repository
from app.schemas import RepositoryCreateRequest, RepositoryResponse

router = APIRouter(prefix="/api/repositories", tags=["repositories"])


@router.post("", response_model=RepositoryResponse)
def create_repository(
    payload: RepositoryCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    url = payload.url.strip()
    if not url.startswith(("https://github.com/", "git@github.com:")):
        raise HTTPException(status_code=400, detail="Please provide a valid GitHub repository URL.")

    repo = Repository(url=url, status="pending")
    db.add(repo)
    db.commit()
    db.refresh(repo)

    background_tasks.add_task(run_indexing, repo.id, url)

    return repo


@router.get("", response_model=list[RepositoryResponse])
def list_repositories(db: Session = Depends(get_db)):
    return db.query(Repository).order_by(Repository.created_at.desc()).all()


@router.get("/{repository_id}", response_model=RepositoryResponse)
def get_repository(repository_id: uuid.UUID, db: Session = Depends(get_db)):
    repo = db.get(Repository, repository_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo
