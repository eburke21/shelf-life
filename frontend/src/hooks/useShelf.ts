import { useCallback, useEffect, useState } from "react";
import { getShelf } from "../api/books";
import type { Book } from "../api/types";

export function useShelf(statusFilter?: string) {
  const [books, setBooks] = useState<Book[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchBooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getShelf(statusFilter);
      setBooks(data.books);
    } catch {
      setError("Failed to load shelf");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    fetchBooks();
  }, [fetchBooks]);

  return { books, loading, error, refetch: fetchBooks };
}
