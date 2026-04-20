import { describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import { getErrorMessage } from "./errorHandler";

describe("getErrorMessage", () => {
  it("returns the duplicate-book message for 409 + DUPLICATE_BOOK code", () => {
    const err = new ApiError(409, "DUPLICATE_BOOK", "ignored");
    expect(getErrorMessage(err)).toBe("This book is already on your shelf.");
  });

  it("maps known status codes to friendly messages", () => {
    expect(getErrorMessage(new ApiError(401, "X", "raw"))).toMatch(/Authentication/);
    expect(getErrorMessage(new ApiError(404, "X", "raw"))).toMatch(/Not found/);
    expect(getErrorMessage(new ApiError(500, "X", "raw"))).toMatch(/Something went wrong/);
  });

  it("falls back to the API message for unknown status codes", () => {
    const err = new ApiError(418, "TEAPOT", "I'm a teapot");
    expect(getErrorMessage(err)).toBe("I'm a teapot");
  });

  it("recognizes 'Failed to fetch' TypeError as a network failure", () => {
    expect(getErrorMessage(new TypeError("Failed to fetch"))).toMatch(/Connection failed/);
  });

  it("returns the message for plain Error instances", () => {
    expect(getErrorMessage(new Error("boom"))).toBe("boom");
  });

  it("returns the fallback for non-Error inputs", () => {
    expect(getErrorMessage("a string", "fallback")).toBe("fallback");
    expect(getErrorMessage(undefined)).toBe("An unexpected error occurred.");
  });
});
