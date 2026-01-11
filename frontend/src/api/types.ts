export type BookStatus =
  | "want_to_read"
  | "reading"
  | "finished"
  | "abandoned";

export interface Book {
  id: string;
  title: string;
  author: string;
  cover_url: string | null;
  description: string | null;
  page_count: number | null;
  open_library_key: string | null;
  google_books_id: string | null;
  user_priority: number;
  status: BookStatus;
  added_at: string;
  last_interacted_at: string;
  finished_at: string | null;
  tags: string[];
}

export interface BookSearchResult {
  open_library_key: string | null;
  google_books_id: string | null;
  title: string;
  author: string;
  cover_url: string | null;
  subjects: string[];
  page_count: number | null;
  first_publish_year: number | null;
  description: string | null;
}

export interface SearchResponse {
  results: BookSearchResult[];
  total: number;
}

export interface ShelfResponse {
  books: Book[];
  total: number;
}

export interface BookCreate {
  title: string;
  author: string;
  cover_url?: string | null;
  description?: string | null;
  page_count?: number | null;
  open_library_key?: string | null;
  google_books_id?: string | null;
  user_priority?: number;
  tags?: string[];
}

export interface BookUpdate {
  status?: BookStatus;
  user_priority?: number;
  tags?: string[];
}
