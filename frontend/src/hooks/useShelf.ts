import { useCallback, useEffect, useState } from "react";
import { getShelf } from "../api/books";
import type { MoodContext, RankedBook } from "../api/types";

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
      const normalizedBooks: RankedBook[] = data.books.map((b) => ({
        ...b,
        rank: "rank" in b ? (b.rank as number | null) : null,
        final_score:
          "final_score" in b ? (b.final_score as number | null) : null,
        score_breakdown:
          "score_breakdown" in b ? b.score_breakdown ?? null : null,
        weighted_breakdown:
          "weighted_breakdown" in b ? b.weighted_breakdown ?? null : null,
        top_factor: "top_factor" in b ? (b.top_factor as string | null) : null,
        explanation:
          "explanation" in b ? (b.explanation as string | null) : null,
      }));
      setBooks(normalizedBooks);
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

  useEffect(() => {
    fetchBooks();
  }, [fetchBooks]);

  return { books, total, loading, error, moodContext, refetch: fetchBooks };
}
