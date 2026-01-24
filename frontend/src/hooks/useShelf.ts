import { useCallback, useEffect, useState } from "react";
import { getShelf } from "../api/books";
import type { Book } from "../api/types";

export function useShelf(statusFilter?: string) {
  const [books, setBooks] = useState<Book[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchBooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getShelf(statusFilter);
      setBooks(data.books);
      setTotal(data.total);
    } catch {
      setError("Failed to load shelf");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    fetchBooks();
  }, [fetchBooks]);

  return { books, total, loading, error, refetch: fetchBooks };
}
