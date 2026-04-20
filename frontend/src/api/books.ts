import { ApiError, apiFetch } from "./client";
import type {
  Book,
  BookCreate,
  BookUpdate,
  BookUpdateResponse,
  ExplanationRefreshResponse,
  ImportPreview,
  ImportResult,
  RankedBook,
  RankedShelfResponse,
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

export async function getShelf(
  status?: string,
  ranked?: boolean,
): Promise<ShelfResponse | RankedShelfResponse> {
  const params = new URLSearchParams();
  if (status) params.set("status", status);
  if (ranked) params.set("ranked", "true");
  const query = params.toString();
  const path = query ? `/books?${query}` : "/books";
  return apiFetch<ShelfResponse | RankedShelfResponse>(path);
}

export async function getBook(id: string): Promise<Book> {
  return apiFetch<Book>(`/books/${id}`);
}

export async function getRankedBook(id: string): Promise<RankedBook> {
  return apiFetch<RankedBook>(`/books/${id}?ranked=true`);
}

export async function updateBook(
  id: string,
  update: BookUpdate,
): Promise<BookUpdateResponse> {
  return apiFetch<BookUpdateResponse>(`/books/${id}`, {
    method: "PATCH",
    body: update,
  });
}

export async function deleteBook(id: string): Promise<void> {
  return apiFetch<void>(`/books/${id}`, { method: "DELETE" });
}

export async function refreshExplanations(
  bookIds: string[],
): Promise<ExplanationRefreshResponse> {
  return apiFetch<ExplanationRefreshResponse>("/explanations/refresh", {
    method: "POST",
    body: { book_ids: bookIds },
  });
}

export async function seedLibrary(): Promise<{ added: number; message: string }> {
  return apiFetch<{ added: number; message: string }>("/books/seed", {
    method: "POST",
  });
}

const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");
const API_TOKEN = import.meta.env.VITE_API_TOKEN ?? "";

export async function importBooks(
  file: File,
  preview: boolean,
): Promise<ImportPreview | ImportResult> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(
    `${API_URL}/api/v1/books/import?preview=${preview}`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${API_TOKEN}` },
      body: formData,
    },
  );

  if (!response.ok) {
    const errorData = await response.json().catch(() => null);
    throw new ApiError(
      response.status,
      errorData?.detail ?? "UNKNOWN",
      errorData?.detail ?? response.statusText,
    );
  }

  return response.json();
}
