from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import Base, engine
from app.routers import chat, repositories

Base.metadata.create_all(bind=engine)

app = FastAPI(title="CodeLens AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(repositories.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}
