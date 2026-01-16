"""Pydantic models for the CSV import flow."""

from pydantic import BaseModel


class MatchedBook(BaseModel):
    """A book successfully matched against Open Library."""

    title: str
    author: str
    open_library_key: str | None = None
    cover_url: str | None = None
    subjects: list[str] = []
    page_count: int | None = None


class ImportPreview(BaseModel):
    """Result of a preview (dry-run) import."""

    matched: int
    skipped_duplicates: int
    unmatched: int
    unmatched_titles: list[str] = []
    matched_books: list[MatchedBook] = []
    preview: bool = True


class ImportResult(BaseModel):
    """Result of a committed import."""

    imported: int
    skipped_duplicates: int
    unmatched: int
    unmatched_titles: list[str] = []
    preview: bool = False
