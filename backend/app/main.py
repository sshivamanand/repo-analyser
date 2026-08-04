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
    # Vite auto-increments the port (5174, 5175, ...) if 5173 is already taken by another
    # running instance - accept any localhost/127.0.0.1 port in dev so that doesn't silently
    # break every API call with an opaque "Failed to fetch".
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(repositories.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}
