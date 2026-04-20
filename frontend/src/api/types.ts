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

export interface MatchedBook {
  title: string;
  author: string;
  open_library_key: string | null;
  cover_url: string | null;
  subjects: string[];
  page_count: number | null;
}

export interface ImportPreview {
  matched: number;
  skipped_duplicates: number;
  unmatched: number;
  unmatched_titles: string[];
  matched_books: MatchedBook[];
  preview: true;
}

export interface ImportResult {
  imported: number;
  skipped_duplicates: number;
  unmatched: number;
  unmatched_titles: string[];
  preview: false;
}

export interface ScoreBreakdown {
  mood_match: number;
  recency_decay: number;
  user_priority: number;
  tag_similarity: number;
  genre_saturation: number;
}

export interface WeightedBreakdown {
  mood_match: number;
  recency_decay: number;
  user_priority: number;
  tag_similarity: number;
  diversity_penalty: number;
}

export interface RankedBook extends Book {
  rank: number | null;
  final_score: number | null;
  score_breakdown: ScoreBreakdown | null;
  weighted_breakdown: WeightedBreakdown | null;
  top_factor: string | null;
  explanation: string | null;
}

export interface ExplanationRefreshResponse {
  explanations: {
    book_id: string;
    explanation: string;
    signals_used: string[];
    created_at: string;
  }[];
  failed: string[];
}

export interface MoodContext {
  last_mood: string;
  mood_summary: string | null;
  checked_in_at: string;
}

export interface RankedShelfResponse {
  books: RankedBook[];
  total: number;
  mood_context: MoodContext | null;
}

export interface RankingConfig {
  mood_match_weight: number;
  recency_weight: number;
  user_priority_weight: number;
  tag_similarity_weight: number;
  diversity_penalty_weight: number;
  half_life_days: number;
}

export interface MoodVector {
  energy: number;
  valence: number;
  cognitive_load: number;
  preferred_tags: string[];
  summary: string | null;
}

export interface MoodLogResponse {
  id: string;
  emoji: string;
  text_input: string | null;
  energy: number;
  valence: number;
  cognitive_load: number;
  preferred_tags: string[];
  summary: string | null;
  created_at: string;
}

export interface MilestoneInfo {
  milestone_type: string;
  label: string;
  description: string;
}

// MilestoneResponse extends MilestoneInfo with the timestamp it was achieved.
// Backend returns the bare MilestoneInfo on mood/book endpoints (no timestamp
// needed for celebrations) and the full Response shape from /streaks.
export interface MilestoneResponse extends MilestoneInfo {
  achieved_at: string;
}

export interface MoodCheckInResponse {
  mood_log_id: string;
  mood_vector: MoodVector;
  used_fallback: boolean;
  explanation_status: string;
  new_milestones: MilestoneInfo[];
}

export interface BookUpdateResponse extends Book {
  new_milestones: MilestoneInfo[];
}

export interface ReadingPace {
  books_per_month: number;
  avg_days_per_book: number | null;
  current_book_days: number | null;
}

export interface NextMilestone {
  milestone_type: string;
  label: string;
  progress: number;
  target: number;
}

export interface StreakStatus {
  current_streak: number;
  longest_streak: number;
  last_active_date: string | null;
  total_books_finished: number;
  total_check_ins: number;
  reading_pace: ReadingPace;
  milestones: MilestoneResponse[];
  next_milestone: NextMilestone | null;
}

export interface LeaderboardRecord {
  category: string;
  value: number;
  achieved_date: string | null;
  book_title: string | null;
}

export interface PersonalLeaderboard {
  records: LeaderboardRecord[];
}
