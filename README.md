# 📚 ShelfLife

**A personalized book ranking engine that dynamically reorders your reading list based on mood, recency, priority, and genre diversity — with LLM-generated explanations for every recommendation. Built with FastAPI, React, TypeScript, and Claude API.**

Everyone has a reading list that grows faster than they can read. Existing tools — Goodreads, Notion lists, spreadsheets — are flat, unsorted backlogs. They tell you *what* you want to read but never *when* or *why now*. ShelfLife fixes this with a multi-signal ranking engine that dynamically reorders your reading list based on mood, recency, priority, and genre diversity, with LLM-generated explanations for every recommendation.

---

## ⚙️ How It Works

### 1. 🎭 Check in with your mood

Select an emoji from the mood grid, optionally add text context. Claude interprets this into a structured mood vector — energy, valence, cognitive load, and preferred tags. No API key? A static fallback map of 12 curated emojis handles it.

### 2. 🔄 Your shelf reranks in real time

The ranking engine scores every book across 5 weighted signals:

| Signal | How it works |
|---|---|
| 🎯 **Mood Match** | Cosine similarity between your mood vector and each book's tag-derived mood centroid |
| ⏳ **Recency Decay** | Exponential decay — books waiting longer rank lower (`e^(-0.693 × days / half_life)`) |
| ⭐ **Priority** | Your 1–5 star rating, normalized to [0, 1] |
| 🏷️ **Tag Similarity** | Jaccard index between your mood's preferred tags and each book's tags |
| 🌈 **Genre Diversity** | Penalty for books in genres you've read recently (rolling window) |

The first four signals are weighted and summed; the diversity penalty is subtracted. All weights are user-adjustable with live normalization.

### 3. 💡 Understand why each book is ranked where it is

Every book shows its score breakdown — a bar chart of each signal's weighted contribution. The top contributing factor is highlighted. LLM-generated "why now" explanations reference both your mood and book attributes in natural language.

---

## ✨ Features

- 🧮 **Multi-signal ranking engine** — Pure function, no side effects, fully testable. Computes 5 signals per book, normalizes weights, sorts, and assigns ranks.
- 🤖 **LLM mood interpretation** — Claude converts emoji + text into a structured mood vector. Falls back to a static emoji-to-mood map when the API is unavailable.
- 💬 **Batch explanation generation** — Top 10 ranked books get natural-language explanations from Claude, cached per mood session via upsert. On-demand refresh available.
- 📥 **Goodreads CSV import** — Two-pass preview/execute pattern. Fuzzy title matching with `difflib.SequenceMatcher` (0.7 threshold). Polite async rate limiting.
- 🔥 **Reading streaks & gamification** — Streak tracking with 48-hour grace period, 9 data-driven milestones, reading pace stats, personal leaderboard. Full-screen celebration overlays with spring physics animations.
- 📊 **Transparent scoring** — Interactive Recharts bar chart per book. 5 tunable weight sliders + recency half-life. Live normalization preview.
- 🔍 **Dual-source book search** — Open Library (primary) + Google Books (fallback when < 3 results). Two-level duplicate detection.
- 🌙 **Dark mode** — Custom `useColorMode` hook with CSS class toggling, localStorage persistence, and system preference detection.
- 📱 **Responsive design** — Mobile-first breakpoints. Icons-only nav on mobile, full labels on desktop. Skeleton loading states matching content dimensions.

---

## 🧱 Tech Stack

| Layer | Technology |
|---|---|
| 🐍 **Backend** | Python 3.12, FastAPI, Pydantic v2, aiosqlite, httpx |
| ⚛️ **Frontend** | React 18, TypeScript (strict), Vite, Chakra UI v3, Framer Motion, Recharts |
| 🤖 **AI** | Claude API (Anthropic SDK) — mood interpretation + explanation generation |
| 🗄️ **Database** | SQLite with WAL mode (8 tables, 4 indexes) |
| 📦 **Package Management** | uv (Python), npm (Node) |
| 🔄 **CI/CD** | GitHub Actions (parallel backend + frontend jobs) |
| 🚢 **Infrastructure** | Docker Compose, Vercel (frontend), Railway (backend) |

---

## 🏗️ Architecture

<img width="4685" height="4646" alt="shelf-life-architecture" src="https://github.com/user-attachments/assets/6c632c7b-d0c1-46d9-a9e7-2832d71b8e4e" />

**Key design decisions:**

- 🧮 **Pure ranking engine** — `rank_shelf()` takes books, mood, config, and recent genres as arguments. No DB access, no side effects. Orchestration (fetching data) is separated from computation (scoring + sorting).
- 🛡️ **Graceful degradation everywhere** — Every external dependency has a fallback. No API key? Static mood map. Claude returns invalid JSON? Empty explanation list. Open Library down? Google Books fallback. Core ranking never breaks.
- 🧅 **Service layer pattern** — Router handlers are thin wrappers. Business logic lives in services. Pure scoring functions live in utils. Each layer is independently testable.
- 🔒 **Pydantic at boundaries, dataclasses internally** — `BaseModel` for API request/response validation. `@dataclass` for internal data transfer where validation overhead isn't needed.

---

## 🚀 Getting Started

### 📋 Prerequisites

- Python 3.12+
- Node.js 20+
- [uv](https://docs.astral.sh/uv/) (Python package manager)

### 🐳 Quick Start (Docker)

```bash
git clone https://github.com/eburke21/shelf-life.git
cd shelf-life
docker compose up
```

Backend runs on `http://localhost:8000`, frontend on `http://localhost:5173`.

### 💻 Local Development

The repo ships with a `Makefile` wrapping the common workflows — run `make` (or `make help`) to see all targets.

```bash
cp .env.example .env          # edit with your values
make install                  # uv sync + npm install

make dev-backend              # terminal 1 — auto-reload on :8000
make dev-frontend             # terminal 2 — Vite dev server on :5173
```

Prefer raw commands? Equivalent longhand:

```bash
# Backend
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend && npm install && npm run dev
```

### 🌱 Seeding Sample Data

A fresh deploy comes pre-populated: on startup, the backend's lifespan hook runs `seed_if_empty()`, which inserts 15 curated books (classic novels, philosophy, cognitive science) **only when the `books` table is empty** — so restarts never duplicate your shelf.

For explicit control during dev:

```bash
make seed                     # seed the current DB (idempotent — skips duplicates)
make reset-db                 # wipe the SQLite file (stop the backend first)
make reset-and-seed           # wipe + reseed in one step, no server needed
```

The `seed` target runs `python -m app.services.seed_service` against the file-backed SQLite DB. To customize the sample library, edit the `SEED_BOOKS` list in [`backend/app/services/seed_service.py`](backend/app/services/seed_service.py).

### 🔐 Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | No | — | Enables AI mood interpretation + explanations. App works fully without it. |
| `SHELFLIFE_API_TOKEN` | No | `dev-token` | Bearer token for API auth |
| `VITE_API_TOKEN` | No | — | Frontend token (must match `SHELFLIFE_API_TOKEN`) |
| `DATABASE_URL` | No | `sqlite:///data/shelflife.db` | SQLite database path |
| `GOOGLE_BOOKS_API_KEY` | No | — | Optional, works without (lower rate limits) |
| `ALLOWED_ORIGINS` | No | `http://localhost:5173` | CORS origins (comma-separated) |
| `VITE_API_URL` | No | — | Backend URL for production (empty = dev proxy) |

See [`.env.example`](.env.example) for full documentation.

---

## 🧪 Testing

**209 backend tests + 13 frontend tests** covering unit, integration, pipeline, end-to-end, performance, and component layers:

```bash
make test                     # run both suites
make test-backend             # pytest only
make test-frontend            # vitest only
```

### 📊 Test Hierarchy

| Layer | Tests | What's covered |
|---|---|---|
| 🧩 **Unit (backend)** | 39 | Scoring functions, CSV parsing, tag-mood mapping, milestones (pure functions) |
| 🔗 **Integration** | 128 | Book CRUD, import, mood, ranking config, explanations, streaks, auth |
| 🚦 **Pipeline** | 8 | Full ranking flow with 10 books, mood-triggered reranking, weight effects |
| 🎬 **E2E** | 1 | Complete user journey: import → add → mood → rank → finish → streak → re-rank |
| ⚡ **Performance** | 2 | 100-book ranked shelf < 500ms, 100-book unranked shelf < 200ms |
| ⚛️ **Frontend (vitest + RTL)** | 13 | Error handler, display constants, useShelf hook (state, optimistic update, error path) |

### 🔍 Linting & Type Checking

```bash
make lint                     # ruff + mypy (backend) + eslint + tsc (frontend)
make format                   # auto-fix backend formatting + lint issues
make typecheck                # mypy + tsc only
```

Raw commands for per-tool invocation:

```bash
# Backend
uv run ruff check app/ tests/          # lint
uv run ruff format --check app/ tests/ # format
uv run mypy app/                       # type check (strict-ish: untyped defs, unused ignores)

# Frontend
npx tsc --noEmit                       # type check
npm run build                          # build check
```

---

## 📁 Project Structure

```
shelf-life/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, lifespan, CORS, router registration
│   │   ├── config.py            # Pydantic Settings (env vars)
│   │   ├── database.py          # Async SQLite connection manager
│   │   ├── auth.py              # Bearer token verification
│   │   ├── routers/             # books, mood, ranking, explanations, streaks, import
│   │   ├── services/            # Business logic (ranking_engine, mood, explanations, etc.)
│   │   ├── models/              # Pydantic request/response models
│   │   └── utils/               # Pure functions (scoring, tag_mood_map, milestones)
│   ├── tests/                   # 209 tests (conftest with in-memory SQLite)
│   └── schema.sql               # 8 tables, 4 indexes, 2 seed rows
├── frontend/
│   └── src/
│       ├── api/                 # Typed fetch wrapper, endpoint functions
│       ├── pages/               # Dashboard, AddBook, BookDetail, StreakCenter, Settings
│       ├── components/          # BookCard, ScoreBreakdown, WeightSliders, MoodCheckIn, etc.
│       ├── hooks/               # useDebounce, useMood, useShelf, useStreak, useColorMode
│       ├── utils/               # Centralized error handler
│       └── theme/               # Chakra v3 design tokens + semantic tokens
├── docker-compose.yml
├── .github/workflows/ci.yml    # Parallel backend + frontend CI
└── .env.example
```

---

## 🚢 Deployment

The app deploys as two services:

- ⚡ **Frontend** → [Vercel](https://vercel.com) (static SPA with `vercel.json` rewrite for React Router)
- 🚂 **Backend** → [Railway](https://railway.app) (FastAPI + persistent volume for SQLite)

---

## 🗄️ Database Schema


```sql
books              -- Core shelf data (title, author, status, priority, timestamps)
book_tags          -- Many-to-many book ↔ tag relationship
mood_logs          -- Emoji + text + interpreted mood vector + raw LLM response
explanations       -- Cached per (book_id, mood_log_id), cascading deletes
interactions       -- Event log (view, status change) for recency decay
streaks            -- Singleton row: current/longest streak, totals, last active
milestones         -- Achievement records (streak, books, genre diversity)
ranking_config     -- Singleton row: 5 weights + half-life, user-adjustable
```

8 tables managing books, tags, mood logs, cached explanations, interaction tracking, streaks, milestones, and ranking configuration. All foreign keys cascade on delete (deleting a book removes its tags, explanations, and interactions).

```mermaid
erDiagram
    books {
        text id PK
        text title
        text author
        text cover_url
        int page_count
        text open_library_key "external id"
        text google_books_id "external id"
        int user_priority "1-5"
        text status "want_to_read|reading|finished|abandoned"
        text added_at
        text last_interacted_at
        text finished_at
    }

    book_tags {
        text id PK
        text book_id FK
        text tag
        int position "0 = primary genre"
        text source "api|user|import"
        text created_at
    }

    mood_logs {
        text id PK
        text emoji
        text text_input "optional"
        real energy "-1.0 to 1.0"
        real valence "-1.0 to 1.0"
        real cognitive_load "0.0 to 1.0"
        text preferred_tags "JSON array"
        text summary "one-sentence reading state"
        text raw_llm_response "for debugging"
        text created_at
    }

    explanations {
        text id PK
        text book_id FK
        text mood_log_id FK
        text explanation "LLM-generated, sentence-truncated"
        text signals_used "JSON array"
        text created_at
    }

    interactions {
        text id PK
        text book_id FK
        text interaction_type "view|start_reading|finish|status_change"
        text created_at
    }

    streaks {
        text id PK "always 'default' (singleton)"
        int current_streak
        int longest_streak
        text last_active_date "UTC date, ISO format"
        int total_books_finished
        int total_check_ins
    }

    milestones {
        text id PK
        text milestone_type "streak_N | books_N | genre_explorer"
        text achieved_at
        text metadata "optional JSON"
    }

    ranking_config {
        text id PK "always 'default' (singleton)"
        real mood_match_weight "auto-normalized"
        real recency_weight "auto-normalized"
        real user_priority_weight "auto-normalized"
        real tag_similarity_weight "auto-normalized"
        real diversity_penalty_weight "subtractive"
        real half_life_days "default 14.0"
    }

    books ||--o{ book_tags : "tagged with"
    books ||--o{ explanations : "explained by"
    books ||--o{ interactions : "logged via"
    mood_logs ||--o{ explanations : "contextualizes"
```

**Notes on the model:**

- 🔁 **Cascading deletes** — `book_tags`, `explanations`, `interactions` all cascade when their parent `books` row is deleted; `explanations` also cascade when their `mood_logs` row is deleted.
- 🔂 **Singleton tables** — `streaks` and `ranking_config` always have exactly one row (`id = 'default'`), seeded in `schema.sql`. Treated as key-value documents.
- 🔐 **Cache key** — `explanations` has a `UNIQUE(book_id, mood_log_id)` constraint so the same book gets a fresh explanation per mood session, written via upsert.
- 📐 **Tag ordering** — `book_tags.position` is what makes "primary genre = `tags[0]`" deterministic; without it, SQLite gives no guarantee on row order for an unsorted `SELECT`.
- 🚫 **No user table** — single-user MVP; auth is a shared bearer token, not a user account.

