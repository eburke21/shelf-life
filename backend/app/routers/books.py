from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.auth import verify_token
from app.models.book import (
    BookCreate,
    BookResponse,
    BookUpdate,
    BookUpdateResponse,
    MilestoneInfo,
    SearchResponse,
    ShelfResponse,
)
from app.services import book_service, streak_service
from app.services.book_service import DuplicateBookError
from app.services.seed_service import seed_library

router = APIRouter(prefix="/api/v1/books", dependencies=[Depends(verify_token)])


@router.get("/search", response_model=SearchResponse)
async def search_books(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(default=10, ge=1, le=50),
) -> SearchResponse:
    return await book_service.search_books(q, limit=limit)


@router.post("", response_model=BookResponse, status_code=201)
async def create_book(book: BookCreate) -> BookResponse:
    try:
        return await book_service.create_book(book)
    except DuplicateBookError:
        raise HTTPException(
            status_code=409,
            detail={
                "error": {
                    "code": "DUPLICATE_BOOK",
                    "message": "This book is already on your shelf",
                }
            },
        ) from None


@router.post("/seed", status_code=201)
async def seed_books() -> dict[str, object]:
    added = await seed_library()
    return {"added": added, "message": f"Seeded {added} books"}


@router.get("")
async def get_books(
    status: str | None = Query(default=None),
    ranked: bool = Query(default=False),
) -> object:
    if ranked:
        return await book_service.get_ranked_shelf(status=status)
    books = await book_service.get_books(status=status)
    return ShelfResponse(books=books, total=len(books))


@router.get("/{book_id}")
async def get_book(book_id: str, ranked: bool = Query(default=False)) -> object:
    """Fetch a single book.

    With `?ranked=true`, returns the book with its current ranking score
    (used by BookDetail to avoid fetching the entire ranked shelf for one card).
    """
    if ranked:
        result = await book_service.get_ranked_book(book_id)
        if result is None:
            raise HTTPException(
                status_code=404,
                detail={"error": {"code": "NOT_FOUND", "message": "Book not found"}},
            )
        return result

    book = await book_service.get_book(book_id)
    if book is None:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": "Book not found"}},
        )
    return book


@router.patch("/{book_id}", response_model=BookUpdateResponse)
async def update_book(book_id: str, update: BookUpdate) -> BookUpdateResponse:
    # Check current status before update (lightweight — no view interaction logged)
    old_status = await book_service.get_book_status(book_id)
    if old_status is None:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": "Book not found"}},
        )

    book = await book_service.update_book(book_id, update)
    if book is None:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": "Book not found"}},
        )

    # Record streak activity when a book is newly finished
    milestones: list[MilestoneInfo] = []
    if update.status and update.status.value == "finished" and old_status != "finished":
        streak_update = await streak_service.record_activity("book_complete")
        milestones = [
            MilestoneInfo(
                milestone_type=m.milestone_type,
                label=m.label,
                description=m.description,
            )
            for m in streak_update.new_milestones
        ]

    return BookUpdateResponse(**book.model_dump(), new_milestones=milestones)


@router.delete("/{book_id}", status_code=204)
async def delete_book(book_id: str) -> Response:
    deleted = await book_service.delete_book(book_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": "Book not found"}},
        )
    return Response(status_code=204)
