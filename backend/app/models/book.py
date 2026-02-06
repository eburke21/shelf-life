from enum import StrEnum

from pydantic import BaseModel, Field


class BookStatus(StrEnum):
    WANT_TO_READ = "want_to_read"
    READING = "reading"
    FINISHED = "finished"
    ABANDONED = "abandoned"


class BookCreate(BaseModel):
    title: str
    author: str
    cover_url: str | None = None
    description: str | None = None
    page_count: int | None = None
    open_library_key: str | None = None
    google_books_id: str | None = None
    user_priority: int = Field(default=3, ge=1, le=5)
    tags: list[str] = Field(default_factory=list)


class BookUpdate(BaseModel):
    status: BookStatus | None = None
    user_priority: int | None = Field(default=None, ge=1, le=5)
    tags: list[str] | None = None


class BookResponse(BaseModel):
    id: str
    title: str
    author: str
    cover_url: str | None = None
    description: str | None = None
    page_count: int | None = None
    open_library_key: str | None = None
    google_books_id: str | None = None
    user_priority: int
    status: BookStatus
    added_at: str
    last_interacted_at: str
    finished_at: str | None = None
    tags: list[str] = Field(default_factory=list)


class MilestoneInfo(BaseModel):
    milestone_type: str
    label: str
    description: str


class BookUpdateResponse(BookResponse):
    new_milestones: list[MilestoneInfo] = Field(default_factory=list)


class BookSearchResult(BaseModel):
    open_library_key: str | None = None
    google_books_id: str | None = None
    title: str
    author: str
    cover_url: str | None = None
    subjects: list[str] = Field(default_factory=list)
    page_count: int | None = None
    first_publish_year: int | None = None
    description: str | None = None


class SearchResponse(BaseModel):
    results: list[BookSearchResult]
    total: int


class ShelfResponse(BaseModel):
    books: list[BookResponse]
    total: int
