from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import close_db, init_db
from app.routers import books, explanations, import_router, mood, ranking, streaks


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(title="ShelfLife API", version="0.1.0", lifespan=lifespan)


@app.get("/api/v1/health")
async def health_check():
    return {"status": "ok"}


app.include_router(books.router)
app.include_router(import_router.router)
app.include_router(mood.router)
app.include_router(ranking.router)
app.include_router(explanations.router)
app.include_router(streaks.router)
