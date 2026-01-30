"""Pydantic models for LLM-generated book explanations."""

from pydantic import BaseModel, Field


class BookExplanation(BaseModel):
    book_id: str
    explanation: str = Field(max_length=280)
    signals_used: list[str] = Field(default_factory=list)


class ExplanationResponse(BaseModel):
    book_id: str
    explanation: str
    signals_used: list[str] = Field(default_factory=list)
    created_at: str


class ExplanationRefreshRequest(BaseModel):
    book_ids: list[str] = Field(min_length=1, max_length=10)


class ExplanationRefreshResponse(BaseModel):
    explanations: list[ExplanationResponse]
    failed: list[str] = Field(default_factory=list)
