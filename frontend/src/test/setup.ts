/**
 * Vitest setup — runs once before each test file.
 * - jest-dom adds matchers like `toBeInTheDocument()`, `toHaveAttribute()`.
 * - Stub VITE_* env vars so api/client.ts can load without a real .env.
 */

import "@testing-library/jest-dom/vitest";

import.meta.env.VITE_API_TOKEN = "test-token";
import.meta.env.VITE_API_URL = "";
