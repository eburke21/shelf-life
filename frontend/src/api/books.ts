import { apiFetch } from "./client";
import type {
  Book,
  BookCreate,
  BookUpdate,
  SearchResponse,
  ShelfResponse,
} from "./types";

export async function searchBooks(
  query: string,
  limit = 10,
): Promise<SearchResponse> {
  return apiFetch<SearchResponse>(
    `/books/search?q=${encodeURIComponent(query)}&limit=${limit}`,
  );
}

export async function addBook(book: BookCreate): Promise<Book> {
  return apiFetch<Book>("/books", { method: "POST", body: book });
}

export async function getShelf(status?: string): Promise<ShelfResponse> {
  const params = status ? `?status=${encodeURIComponent(status)}` : "";
  return apiFetch<ShelfResponse>(`/books${params}`);
}

export async function getBook(id: string): Promise<Book> {
  return apiFetch<Book>(`/books/${id}`);
}

export async function updateBook(
  id: string,
  update: BookUpdate,
): Promise<Book> {
  return apiFetch<Book>(`/books/${id}`, { method: "PATCH", body: update });
}

export async function deleteBook(id: string): Promise<void> {
  return apiFetch<void>(`/books/${id}`, { method: "DELETE" });
}
