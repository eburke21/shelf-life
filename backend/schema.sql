-- ShelfLife Database Schema

-- Books on the user's shelf
CREATE TABLE IF NOT EXISTS books (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    cover_url TEXT,
    description TEXT,
    page_count INTEGER,
    open_library_key TEXT,
    google_books_id TEXT,
    user_priority INTEGER DEFAULT 3,
    status TEXT DEFAULT 'want_to_read',
    added_at TEXT NOT NULL,
    last_interacted_at TEXT NOT NULL,
    finished_at TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Tags/subjects associated with books (many-to-many).
-- `position` preserves the order tags were applied (0 = primary genre).
-- Without it, SQLite gives no row-order guarantee for SELECT without ORDER BY.
CREATE TABLE IF NOT EXISTS book_tags (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    source TEXT DEFAULT 'api',
    created_at TEXT DEFAULT (datetime('now')),
    UNIQUE(book_id, tag)
);

CREATE INDEX IF NOT EXISTS idx_book_tags_tag ON book_tags(tag);
CREATE INDEX IF NOT EXISTS idx_book_tags_book_id ON book_tags(book_id);

-- Mood check-in logs
CREATE TABLE IF NOT EXISTS mood_logs (
    id TEXT PRIMARY KEY,
    emoji TEXT NOT NULL,
    text_input TEXT,
    energy REAL NOT NULL,
    valence REAL NOT NULL,
    cognitive_load REAL NOT NULL,
    preferred_tags TEXT,
    summary TEXT,
    raw_llm_response TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_mood_logs_created ON mood_logs(created_at DESC);

-- Cached ranking explanations
CREATE TABLE IF NOT EXISTS explanations (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    mood_log_id TEXT NOT NULL REFERENCES mood_logs(id) ON DELETE CASCADE,
    explanation TEXT NOT NULL,
    signals_used TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    UNIQUE(book_id, mood_log_id)
);

-- Interaction events (for decay reset + analytics)
CREATE TABLE IF NOT EXISTS interactions (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    interaction_type TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_interactions_book ON interactions(book_id, created_at DESC);

-- Reading streak and gamification state
CREATE TABLE IF NOT EXISTS streaks (
    id TEXT PRIMARY KEY,
    current_streak INTEGER DEFAULT 0,
    longest_streak INTEGER DEFAULT 0,
    last_active_date TEXT,
    total_books_finished INTEGER DEFAULT 0,
    total_check_ins INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Milestone achievements
CREATE TABLE IF NOT EXISTS milestones (
    id TEXT PRIMARY KEY,
    milestone_type TEXT NOT NULL,
    achieved_at TEXT DEFAULT (datetime('now')),
    metadata TEXT
);

-- User-adjustable ranking weights
CREATE TABLE IF NOT EXISTS ranking_config (
    id TEXT PRIMARY KEY DEFAULT 'default',
    mood_match_weight REAL DEFAULT 0.30,
    recency_weight REAL DEFAULT 0.25,
    user_priority_weight REAL DEFAULT 0.20,
    tag_similarity_weight REAL DEFAULT 0.15,
    diversity_penalty_weight REAL DEFAULT 0.10,
    half_life_days REAL DEFAULT 14.0,
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Seed default rows
INSERT OR IGNORE INTO ranking_config (id) VALUES ('default');
INSERT OR IGNORE INTO streaks (id) VALUES ('default');
