import { ApiError } from "../api/client";
import { toaster } from "../components/Toaster";

interface ErrorMessages {
  [statusCode: number]: string;
}

const DEFAULT_MESSAGES: ErrorMessages = {
  401: "Authentication failed. Check your API token.",
  403: "You don't have permission to do that.",
  404: "Not found. It may have been removed.",
  409: "This book is already on your shelf.",
  422: "Invalid request. Please check your input.",
  500: "Something went wrong. Please try again.",
  503: "Service temporarily unavailable. Please try again later.",
};

export function getErrorMessage(error: unknown, fallback?: string): string {
  if (error instanceof ApiError) {
    if (error.code === "DUPLICATE_BOOK") {
      return "This book is already on your shelf.";
    }
    return DEFAULT_MESSAGES[error.status] ?? error.message ?? fallback ?? "An error occurred.";
  }

  if (error instanceof TypeError && error.message === "Failed to fetch") {
    return "Connection failed. Check your internet and try again.";
  }

  if (error instanceof Error) {
    return error.message;
  }

  return fallback ?? "An unexpected error occurred.";
}

export function showErrorToast(error: unknown, title = "Error", fallback?: string): void {
  toaster.create({
    title,
    description: getErrorMessage(error, fallback),
    type: "error",
  });
}
