/**
 * Shared display constants used by multiple components/pages.
 * Centralized so renaming a status or adding a milestone touches one file.
 */

import type { BookStatus } from "../api/types";

// Emoji shown for each milestone type — used by MilestoneCelebration overlay
// and the StreakCenter milestones grid.
export const MILESTONE_EMOJIS: Record<string, string> = {
  streak_3: "🌱",
  streak_7: "⚔️",
  streak_14: "🎯",
  streak_30: "👑",
  streak_100: "💯",
  books_5: "📚",
  books_10: "🔟",
  books_25: "🐛",
  genre_explorer: "🧭",
};

// Default emoji when a milestone type is unrecognized (forward-compat).
export const DEFAULT_MILESTONE_EMOJI = "🏆";

// Chakra colorPalette per book status, plus user-facing label.
export const STATUS_META: Record<BookStatus, { color: string; label: string }> = {
  want_to_read: { color: "blue", label: "Want to Read" },
  reading: { color: "green", label: "Reading" },
  finished: { color: "purple", label: "Finished" },
  abandoned: { color: "gray", label: "Abandoned" },
};

// Ordered list for status-picker UIs (BookDetail dropdown, Dashboard tabs).
export const STATUS_OPTIONS: { value: BookStatus; label: string }[] = [
  { value: "want_to_read", label: STATUS_META.want_to_read.label },
  { value: "reading", label: STATUS_META.reading.label },
  { value: "finished", label: STATUS_META.finished.label },
  { value: "abandoned", label: STATUS_META.abandoned.label },
];
