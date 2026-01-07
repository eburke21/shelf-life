from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.auth import verify_token
from app.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(title="ShelfLife API", version="0.1.0", lifespan=lifespan)


@app.get("/api/v1/health")
async def health_check():
    return {"status": "ok"}


@app.get("/api/v1/books", dependencies=[Depends(verify_token)])
async def get_books():
    return {"books": [], "total": 0}
