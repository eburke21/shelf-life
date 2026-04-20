import { useCallback, useEffect, useState } from "react";
import { getShelf } from "../api/books";
import type { Book, MoodContext, RankedBook } from "../api/types";

/**
 * Normalize the union response (ShelfResponse | RankedShelfResponse) into a
 * single RankedBook[] shape. The unranked path leaves all ranked-only fields
 * as null so consumers can rely on a stable shape.
 */
function normalizeBook(b: Book | RankedBook): RankedBook {
  const r = b as Partial<RankedBook> & Book;
  return {
    ...b,
    rank: r.rank ?? null,
    final_score: r.final_score ?? null,
    score_breakdown: r.score_breakdown ?? null,
    weighted_breakdown: r.weighted_breakdown ?? null,
    top_factor: r.top_factor ?? null,
    explanation: r.explanation ?? null,
  };
}

export function useShelf(statusFilter?: string, ranked?: boolean) {
  const [books, setBooks] = useState<RankedBook[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [moodContext, setMoodContext] = useState<MoodContext | null>(null);

  const fetchBooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getShelf(statusFilter, ranked);
      setBooks(data.books.map(normalizeBook));
      setTotal(data.total);
      setMoodContext(
        "mood_context" in data ? (data.mood_context ?? null) : null,
      );
    } catch {
      setError("Failed to load shelf");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, ranked]);

  /**
   * Optimistically update one book's explanation without refetching the whole
   * shelf. Used by BookCard after a successful "Generate explanation" call so
   * the displayed text is the single source of truth (the hook's state).
   */
  const setBookExplanation = useCallback((bookId: string, explanation: string) => {
    setBooks((prev) =>
      prev.map((b) => (b.id === bookId ? { ...b, explanation } : b)),
    );
  }, []);

  useEffect(() => {
    fetchBooks();
  }, [fetchBooks]);

  return {
    books,
    total,
    loading,
    error,
    moodContext,
    refetch: fetchBooks,
    setBookExplanation,
  };
}
