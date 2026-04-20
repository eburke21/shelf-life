import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getShelf } from "../api/books";
import type { Book, ShelfResponse } from "../api/types";
import { useShelf } from "./useShelf";

// Module mock — replaces the export getShelf reads at import time.
// Using vi.spyOn doesn't work here because useShelf binds the imported
// `getShelf` reference at module-load, before the spy can intercept it.
vi.mock("../api/books", () => ({
  getShelf: vi.fn(),
}));

const mockGetShelf = vi.mocked(getShelf);

const sampleBook: Book = {
  id: "book-1",
  title: "Dune",
  author: "Frank Herbert",
  cover_url: null,
  description: null,
  page_count: null,
  open_library_key: null,
  google_books_id: null,
  user_priority: 3,
  status: "want_to_read",
  added_at: "2026-01-01T00:00:00Z",
  last_interacted_at: "2026-01-01T00:00:00Z",
  finished_at: null,
  tags: ["sci-fi"],
};

const unrankedResponse: ShelfResponse = {
  books: [sampleBook],
  total: 1,
};

beforeEach(() => {
  mockGetShelf.mockReset();
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("useShelf", () => {
  it("normalizes unranked books with null ranked fields", async () => {
    mockGetShelf.mockResolvedValue(unrankedResponse);

    const { result } = renderHook(() => useShelf());

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.books).toHaveLength(1);
    const book = result.current.books[0];
    expect(book.id).toBe("book-1");
    // All ranked-only fields default to null on the unranked path.
    expect(book.rank).toBeNull();
    expect(book.final_score).toBeNull();
    expect(book.score_breakdown).toBeNull();
    expect(book.explanation).toBeNull();
  });

  it("setBookExplanation updates the explanation in-place without refetching", async () => {
    mockGetShelf.mockResolvedValue(unrankedResponse);

    const { result } = renderHook(() => useShelf());
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(mockGetShelf).toHaveBeenCalledTimes(1);

    act(() => {
      result.current.setBookExplanation("book-1", "fresh explanation");
    });

    expect(result.current.books[0].explanation).toBe("fresh explanation");
    // Critical: no refetch was triggered — this is the optimistic-update path.
    expect(mockGetShelf).toHaveBeenCalledTimes(1);
  });

  it("setBookExplanation no-ops for unknown book ids (safe)", async () => {
    mockGetShelf.mockResolvedValue(unrankedResponse);
    const { result } = renderHook(() => useShelf());
    await waitFor(() => expect(result.current.loading).toBe(false));

    act(() => {
      result.current.setBookExplanation("nonexistent", "should be ignored");
    });

    expect(result.current.books[0].explanation).toBeNull();
  });

  it("surfaces an error message when the API throws", async () => {
    mockGetShelf.mockRejectedValue(new Error("network down"));
    const { result } = renderHook(() => useShelf());

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.error).toBe("Failed to load shelf");
    expect(result.current.books).toEqual([]);
  });
});
