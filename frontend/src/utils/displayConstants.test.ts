import { describe, expect, it } from "vitest";
import { MILESTONE_EMOJIS, STATUS_META, STATUS_OPTIONS } from "./displayConstants";

// These tests are deliberately small — they catch drift between the backend's
// milestone/status definitions and the frontend's display maps. If you add a
// milestone in `app/utils/milestones.py`, this test is the lighthouse that says
// "you forgot to add an emoji for it."

describe("MILESTONE_EMOJIS", () => {
  it("has exactly the 9 milestone types defined by the backend", () => {
    const expected = [
      "streak_3",
      "streak_7",
      "streak_14",
      "streak_30",
      "streak_100",
      "books_5",
      "books_10",
      "books_25",
      "genre_explorer",
    ];
    expect(Object.keys(MILESTONE_EMOJIS).sort()).toEqual(expected.sort());
  });
});

describe("STATUS_META", () => {
  it("covers all four BookStatus values", () => {
    expect(Object.keys(STATUS_META).sort()).toEqual([
      "abandoned",
      "finished",
      "reading",
      "want_to_read",
    ]);
  });

  it("STATUS_OPTIONS preserves the canonical user-facing order", () => {
    // Order matters in the BookDetail dropdown — "Want to Read" first because
    // that's the most common state for newly added books.
    expect(STATUS_OPTIONS.map((o) => o.value)).toEqual([
      "want_to_read",
      "reading",
      "finished",
      "abandoned",
    ]);
  });
});
