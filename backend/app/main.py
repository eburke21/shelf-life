import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import close_db, init_db
from app.routers import books, explanations, import_router, mood, ranking, streaks
from app.services.seed_service import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await init_db()
    await seed_if_empty()
    yield
    await close_db()


app = FastAPI(title="ShelfLife API", version="0.1.0", lifespan=lifespan)

# CORS — needed when frontend and backend are on different origins (Vercel + Railway).
# Auth is via Authorization: Bearer <token>, not cookies, so credentials are not needed.
# Wildcard methods/headers are only safe when allow_credentials=False (CORS spec).
_origins_raw = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173")
allowed_origins = [o.strip() for o in _origins_raw.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/api/v1/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(books.router)
app.include_router(import_router.router)
app.include_router(mood.router)
app.include_router(ranking.router)
app.include_router(explanations.router)
app.include_router(streaks.router)
