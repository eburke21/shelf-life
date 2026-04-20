# ShelfLife

Personalized book ranking engine. Dynamically reorders a user's reading list based on mood, recency, priority, and genre diversity — with LLM-generated explanations for every recommendation.

## Project Structure

Monorepo with two services:

```
backend/          Python (FastAPI) — API server, ranking engine, LLM integration
frontend/         TypeScript (React + Vite) — dashboard, shelf management, mood check-in
docker-compose.yml
```

## Current State

Phase 8 complete (Polish, Error States, Responsive Design, Testing & Deployment). Centralized error handler with status code mapping. Skeleton loading states on BookDetail, StreakCenter, Settings. Persistent NavBar with active route highlighting, responsive emoji/milestone grids. Dark mode infrastructure (semantic tokens, custom `useColorMode` hook, Settings toggle). CORS middleware for split-domain deployment. Configurable `VITE_API_URL` for production. Multi-stage frontend Docker build. SPA routing via `vercel.json`. Full pipeline integration tests, E2E flow test, performance benchmarks. 201 backend tests passing. Deployment guide in `dev-docs/deploy.md`. Phases 9+ not started.

Spec: `dev-docs/spec.md` | Plan: `dev-docs/plan.md` | Learnings: `dev-docs/key-learnings.md` | Progress: `dev-docs/progress.md`

## Tech Stack

- **Backend:** FastAPI, Python 3.12+, Pydantic v2, aiosqlite, httpx, anthropic SDK
- **Frontend:** React 18, TypeScript, Vite, Chakra UI v3, Framer Motion, Recharts, React Router
- **Database:** SQLite (schema in `backend/schema.sql`, no migration framework — idempotent `CREATE TABLE IF NOT EXISTS`)
- **Package management:** uv (Python), npm (Node)
- **Infrastructure:** Docker Compose, GitHub Actions CI, Vercel (frontend), Railway (backend)

## Running the Project

```bash
# Docker (full stack)
docker compose up           # backend :8000, frontend :5173

# Local dev
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

## Running Tests & Checks

```bash
# Backend (run from backend/)
uv run pytest -v                          # 201 tests (auth, DB, API clients, integration, CSV import, mood, ranking, explanations, streaks, pipeline, e2e, performance)
uv run ruff check app/ tests/
uv run ruff format --check app/ tests/
uv run mypy app/

# Frontend (run from frontend/)
npx tsc --noEmit
npm run build
```

## Code Style

### Python
- Ruff for linting and formatting. Line length 100, target Python 3.12.
- Lint rules: E, F, I, N, UP, B, SIM (pyflakes, pycodestyle, isort, naming, pyupgrade, bugbear, simplify).
- Type hints expected. mypy configured with `warn_return_any` and `warn_unused_configs`.
- Async throughout — use `async def` for route handlers and service functions.
- Use `from datetime import UTC, datetime` and `datetime.now(UTC)` — not `timezone.utc` (Ruff UP017).
- Use `raise ... from None` when catching one exception and raising a different one in route handlers (Ruff B904).
- Tests use pytest with `asyncio_mode = "auto"` — no need for `@pytest.mark.asyncio`.

### TypeScript
- Strict mode enabled. `erasableSyntaxOnly` is on — no parameter properties or enums.
- No unused locals or parameters.
- Use explicit field declarations + constructor assignment instead of `constructor(public x: T)`.

## Architecture Patterns

- **Auth:** Simple bearer token via `Authorization: Bearer <token>` header. Token set in `SHELFLIFE_API_TOKEN` env var. Health endpoint (`/api/v1/health`) is exempt. Use `dependencies=[Depends(verify_token)]` on routes or routers.
- **Database:** Single connection managed in `app/database.py`. Foreign keys enabled via pragma. WAL journal mode. Schema runs on every startup (idempotent). After schema, `_apply_migrations()` runs `PRAGMA table_info` checks and `ALTER TABLE ADD COLUMN` for fields added to already-existing databases (the "barely a migration" pattern — extends without an Alembic dependency). `transaction()` async context manager wraps multi-statement writes in `BEGIN IMMEDIATE`/`COMMIT`/`ROLLBACK` for atomicity. Single shared connection limits concurrent-write isolation — fine for the single-user MVP, documented in `dev-docs/deploy.md`. Tests use in-memory SQLite via `init_db(connection=conn)`.
- **Config:** `app/config.py` uses `pydantic-settings` BaseSettings. Fields auto-map to uppercase env vars. Defaults allow running without `.env`.
- **API client:** `frontend/src/api/client.ts` exports `apiFetch<T>()` generic wrapper. Injects auth header automatically. Throws typed `ApiError` on failure (carries `status` and `code` fields).
- **Frontend theming:** Chakra v3 system in `src/theme/index.ts`. Colors: cream `#FFF8F0`, navy `#1B2A4A`, amber `#D4A574`.
- **API proxy:** Vite dev server proxies `/api` requests to `localhost:8000`.
- **Service layer:** Business logic lives in `app/services/` — router handlers are thin wrappers. Services own DB queries, validation (duplicates, tag normalization), and interaction logging.
- **External API clients:** `app/services/openlibrary.py` (primary) and `app/services/googlebooks.py` (fallback when < 3 OL results). Both use `httpx.AsyncClient` with 5s timeout, return dataclasses. Mocked in tests via `unittest.mock.patch` at the import boundary.
- **Pydantic vs dataclasses:** Pydantic `BaseModel` for API request/response boundaries (validation, serialization). Plain `@dataclass` for internal data transfer (API client results).
- **Tag normalization:** `_normalize_tags()` — lowercase, strip, deduplicate, cap at 20. Runs on both create and update.
- **Tag ordering (`book_tags.position`):** Each tag row has an explicit `position INTEGER` (0 = primary genre). Insertion preserves the normalized list's order; reads always `ORDER BY position ASC`. Replaces the old "first row SQLite happens to return" assumption with a deterministic contract — `tags[0]` is the primary genre, used identically by the ranking engine, recent-genres query, and the `genre_explorer` milestone count.
- **Duplicate detection:** Two-level check before insert: (1) `open_library_key` match, (2) case-insensitive `title + author` match. Raises `book_service.DuplicateBookError` (typed exception, not stringly-typed `ValueError`); router converts to HTTP 409.
- **Toast notifications:** Chakra v3 Toaster with render function pattern. `toaster` instance created via `createToaster()`, mounted once in `App.tsx`, called imperatively from any component.
- **Test fixtures:** `tests/conftest.py` with `autouse=True` fixture monkey-patches `database._connection` with in-memory SQLite. Shared `client` fixture uses `ASGITransport`.
- **CSV import (preview/execute):** Two-pass pattern — `preview=true` returns matched/unmatched counts without DB writes; `preview=false` inserts books. Both passes share `_match_book()` and `_is_duplicate()` for consistent results.
- **Fuzzy title matching:** `difflib.SequenceMatcher` with 0.7 threshold compares CSV titles against Open Library results. Polite rate limiting (100ms `asyncio.sleep` between API calls).
- **File upload handling:** `POST /api/v1/books/import` uses FastAPI `UploadFile` for multipart/form-data. Frontend uses native `fetch` with `FormData` (not `apiFetch`) — browser must set `Content-Type: multipart/form-data` boundary automatically.
- **Goodreads CSV parsing:** `utf-8-sig` encoding handles BOM. Validates required columns (`Title`, `Author`). Filters by `Exclusive Shelf` (default: `to-read`).
- **Mood interpretation (LLM with fallback):** `interpret_mood()` sends emoji + optional text to Claude (`claude-sonnet-4-20250514`, `max_tokens=300`, `temperature=0.3`). On API error, invalid JSON, or missing key: falls back to static `EMOJI_MOOD_MAP`. Returns `(MoodVector, raw_llm_response, used_fallback)` tuple. App works without `ANTHROPIC_API_KEY` — fallback mode is the default.
- **Static emoji-to-mood map:** 12 curated emojis with predefined `energy`, `valence`, `cognitive_load`, `preferred_tags`, and `summary`. Unknown emojis get neutral defaults. Uses `TypedDict` (not Pydantic) since it's trusted static data.
- **Mood storage:** `mood_logs` table stores emoji, text_input, vector fields, `preferred_tags` as JSON, and `raw_llm_response` for debugging. History queries use `ORDER BY created_at DESC LIMIT ?`.
- **MoodCheckIn component:** 4×3 emoji grid with Framer Motion `AnimatePresence` for expand/collapse animation. Collapses to single-line summary after successful submit. `onMoodSubmit` callback triggers parent refetch.
- **Ranking engine (pure function):** `rank_shelf()` in `app/services/ranking_engine.py` takes books, mood, config, and recent genres as arguments — no DB access, no side effects. Computes 5 raw signals per book, normalizes 4 additive weights to sum=1.0, applies weights, subtracts diversity penalty, sorts descending, assigns ranks. Orchestration (fetching mood/config/genres) happens in `book_service.get_ranked_shelf()`.
- **Scoring functions:** Pure utilities in `app/utils/scoring.py`. Recency: exponential decay `exp(-0.693 * days / half_life)`. Priority: linear normalization 1–5 → 0–1. Tag similarity: Jaccard index. Genre saturation: ratio of same-genre in rolling window.
- **TAG_MOOD_MAP:** 35 tag-to-mood-vector mappings in `app/utils/tag_mood_map.py`. Each tag maps to `(energy, valence, cognitive_load)` tuple. `get_book_mood_centroid()` averages matched tags. `compute_mood_match()` uses cosine similarity shifted to [0,1].
- **Ranked shelf endpoint:** `GET /api/v1/books?ranked=true` returns `RankedShelfResponse` with per-book rank, final_score, raw `score_breakdown`, weighted `weighted_breakdown`, and `top_factor`. Falls back gracefully when no mood exists. Backward compatible — `ranked=false` (default) returns original `ShelfResponse`.
- **Ranking config:** `GET/PUT /api/v1/ranking/config` with 5 weights + `half_life_days`. `update_config()` auto-normalizes the 4 additive weights (mood, recency, priority, tag_sim) to sum=1.0. Diversity penalty weight is separate (subtractive, not additive).
- **Deferred imports:** `get_ranked_shelf()` uses function-level imports to avoid circular dependencies between `book_service` and `mood_service`/`ranking_engine`. Return type is `-> object` since the deferred type can't be referenced in the annotation.
- **Score breakdown models:** Two Pydantic models — `ScoreBreakdown` (raw 0–1 signal values) and `WeightedBreakdown` (signal × weight). Both attached to `RankedBookResponse`. Frontend uses weighted values for the bar chart.
- **ScoreBreakdown component:** Recharts horizontal `BarChart` with 5 color-coded factors. Shows top 2 contributing factors as text. Colors: Mood Match blue `#4A90D9`, Recency green `#50C878`, Priority amber `#D4A574`, Tag Match purple `#9B59B6`, Diversity red `#E74C3C`.
- **WeightSliders component:** Chakra v3 `SliderRoot`/`SliderControl`/`SliderTrack`/`SliderRange`/`SliderThumb` for 5 weights (0–100%) + half-life (7–60 days). Live normalization preview. Reset to Defaults + Save buttons.
- **Animated shelf reordering:** Framer Motion `layout` prop on BookCard's `motion.div` enables FLIP animation when shelf re-ranks. `LayoutGroup` + `AnimatePresence` in Dashboard coordinate animations. Stable keys (book IDs) required.
- **Seed library:** `POST /api/v1/books/seed` inserts 15 curated books (5 classic novels, 5 philosophy, 5 cognitive science) via `seed_service.py`. Reuses `create_book()` for dedup/tag normalization consistency. Empty state UI has "Seed Sample Library" button.
- **Explanation generation (batch LLM):** `generate_explanations_batch()` sends up to 10 books + mood context to Claude (`claude-sonnet-4-20250514`, `max_tokens=1500`, `temperature=0.7`) with a system prompt that enforces structured JSON output. Validates `book_id` against sent book set, truncates at sentence boundary if >280 chars. Returns empty list on any failure (no API key, API error, parse error).
- **Explanation system prompt:** Instructs Claude to return a JSON array of `{book_id, explanation, signals_used}`. Key constraints: 1-2 sentences under 250 chars, must reference user mood AND a book attribute, second person voice, valid signals vocabulary. "ONLY valid JSON, no markdown, no preamble" prevents markdown wrapping.
- **Sentence-boundary truncation:** `_truncate_at_sentence(text, max_len)` scans backward from `max_len` for `.`, `!`, or `?`. Falls back to hard truncate with `...` if no sentence boundary found. Prompt says 250 chars, code enforces 280 — gives the LLM slack.
- **Explanation caching:** `explanations` table keyed by `UNIQUE(book_id, mood_log_id)`. Same book gets different explanations per mood session. Upsert via `ON CONFLICT DO UPDATE`. Both FKs cascade on delete (books and mood_logs).
- **Explanation status in mood response:** `MoodCheckInResponse` includes `explanation_status: str` — `"pending"` (background task scheduled), `"none"` (no API key, skipped). Lightweight signaling without returning explanations in the mood response.
- **Mood check-in explanation wiring (background task):** `_generate_explanations_for_mood()` is scheduled via FastAPI `BackgroundTasks` so the LLM round-trip (3-10s) doesn't block the user-visible response. The mood endpoint returns immediately with `explanation_status="pending"`; the frontend's ranked-shelf refetch picks up explanations as they're cached. Skipped entirely when `ANTHROPIC_API_KEY` is unset (`explanation_status="none"`). Uses deferred imports to avoid circular deps. Entire block wrapped in try/except — failures never break mood check-in.
- **AsyncAnthropic singleton + retry:** Both `mood_service` and `explanation_service` use a lazy `_get_client()` that returns a module-level `anthropic.AsyncAnthropic` (built on first use, reused thereafter — no per-request connection pool churn). All `messages.create` calls are wrapped in `app.utils.llm_retry.call_with_retry()`, which retries transient HTTP 429/500/502/503/529 with exponential backoff (300ms → 900ms by default). Tests patch `_get_client` directly to inject mocks.
- **Ranked shelf with explanations:** `get_ranked_shelf()` calls `get_cached_explanations(book_ids, latest_mood.id)` after ranking and attaches `explanation` field to each `RankedBookResponse`. Returns `None` when no cached explanation exists.
- **Explanation refresh endpoint:** `POST /api/v1/explanations/refresh` accepts `{book_ids: list[str]}` (min 1, max 10). Returns partial success: `{explanations: [...], failed: [...]}`. Fetches book data, uses latest mood context, generates via Claude, caches results.
- **BookCard explanation display:** Shows italic explanation text with Framer Motion `AnimatePresence` fade-in when present. Shows "Generate explanation" link when `null`. State is owned by `useShelf` (via the `setBookExplanation` setter passed as `onExplanationGenerated`); BookCard renders `book.explanation` directly with no local override, so a parent refetch can never surface a stale local value. `e.stopPropagation()` prevents card navigation on link click.
- **BookDetail single-book ranking fetch:** `BookDetail` calls `getRankedBook(id)` (`GET /books/{id}?ranked=true`) instead of pulling the entire ranked shelf. The backend runs the ranking engine and returns just the matching `RankedBookResponse`, avoiding a 100-book payload to render one card.
- **Graceful degradation (explanations):** No `ANTHROPIC_API_KEY` → mood router skips background scheduling, returns `explanation_status="none"` → `explanation=null` in ranked shelf → BookCard shows "Generate explanation" link → refresh also returns `[]`. Core ranking never blocked.
- **Refresh partial-success retry:** `POST /api/v1/explanations/refresh` first tries a single batch call; if Claude silently drops some books from the JSON response, it retries each missing book individually. Only books that fail BOTH passes are reported in `failed`. Recovers from Claude trimming long batched outputs.
- **Streak tracking (singleton row + UTC date logic):** `streaks` table has a single `id='default'` row seeded in `schema.sql`. `record_activity()` compares `last_active_date` to *UTC* today (`datetime.now(UTC).date()`, not `date.today()`, to match the UTC timestamps used on writes). Same day → no streak change (idempotent); yesterday or 2 days ago → increment (48h grace period); older → reset to 1. Counters (`total_check_ins`, `total_books_finished`) always increment regardless of streak change. Returns `StreakUpdate` with `streak_changed` and `reset` flags.
- **Data-driven milestones:** `MILESTONE_DEFINITIONS` in `app/utils/milestones.py` — static dict of 9 milestones (5 streak, 3 books, 1 genre). `check_milestones()` is a pure function: takes current stats + achieved set, returns newly unlocked types. Adding a milestone = adding a dict entry. Naming convention (`streak_`, `books_`, `genre_explorer`) doubles as routing for which stat to compare.
- **Milestone detection + recording:** `_check_and_record_milestones()` queries achieved milestone types from DB, passes to pure `check_milestones()`, INSERTs new ones, returns `list[MilestoneResponse]`. Separation keeps detection testable (7 pure function tests) and recording side-effect-free in the pure layer.
- **Cross-cutting streak wiring (response piggyback):** Instead of a separate polling endpoint, milestone data rides along on existing responses. Mood check-in → `record_activity("check_in")` → `new_milestones` field on `MoodCheckInResponse`. Book finish → `record_activity("book_complete")` → `new_milestones` field on `BookUpdateResponse`. Zero additional API calls for the frontend.
- **BookUpdateResponse (model inheritance):** Extends `BookResponse` with optional `new_milestones: list[MilestoneInfo]` field. Only PATCH returns this type; GET endpoints still return `BookResponse`. Keeps the base model clean while adding gamification data where relevant.
- **Lightweight status query:** `get_book_status(book_id)` returns only the status column (`SELECT status FROM books WHERE id = ?`) without logging a "view" interaction. Used in the update handler to detect "newly finished" transitions without polluting interaction data.
- **Expired streak (display vs. stored state):** `get_streak_status()` returns `current_streak = 0` when `last_active_date` is > 2 days ago, without modifying the DB. The actual reset to 1 happens on the next `record_activity()` call. Lazy evaluation — read functions present derived views, mutations happen in one centralized place.
- **MilestoneInfo duplication:** Both `models/mood.py` and `models/book.py` define their own `MilestoneInfo` class (same shape) to avoid cross-module imports. Keeps each model file self-contained at the cost of a small DRY violation.
- **Reading pace calculator:** `calculate_pace()` computes 3 metrics: books per month (total / months since first finish), avg days per book (from `start_reading` interaction to `finished_at`), and current book days (days since most recent book entered "reading"). Returns `ReadingPace` with nullable fields for missing data.
- **Personal leaderboard:** `get_leaderboard()` computes 4 personal best records via separate SQL queries: longest streak (from streaks table), most books in a month (`GROUP BY strftime('%Y-%m', finished_at)`), most diverse month (COUNT DISTINCT tags), fastest read (min days from start_reading to finish). Returns `PersonalLeaderboard` with `list[LeaderboardRecord]`.
- **Streak widget (conditional animation tiers):** `getFlameStyle()` returns size/color/glow/pulse based on streak thresholds (4/8/15/30). Discrete tiers create "level up" moments. Pulse uses Framer Motion `scale: [1, 1.15, 1]` on infinite repeat. Glow uses CSS `filter: drop-shadow()`. Progress bar shows next milestone completion percentage.
- **Milestone celebration overlay:** Full-screen overlay with Framer Motion spring physics (`stiffness: 260, damping: 20`). Three animation layers: backdrop fade → card spring → staggered content (emoji bounce at 200ms, text fade at 400ms, confetti wave at 500ms + 100ms × index). Auto-dismiss via `setTimeout(4000)` with `clearTimeout` cleanup.
- **Streak-at-risk detection:** Client-side date diff between `last_active_date` and today. Shows orange warning banner on Dashboard when diff is exactly 1 day (streak will expire tomorrow if no activity). Purely presentational — no backend endpoint needed.
- **Centralized error handler:** `frontend/src/utils/errorHandler.ts` maps `ApiError` status codes and error codes to user-friendly messages. `getErrorMessage(error)` returns a string (for inline display); `showErrorToast(error)` wraps it in a toast. Handles `TypeError("Failed to fetch")` for network failures. Parameter type is `unknown` with `instanceof` narrowing cascade.
- **Skeleton loading states:** Chakra UI `Skeleton` components replace "Loading..." text. Skeleton dimensions match real content shapes (book cover 180×260, title 60% width, author 40% width). Grid skeletons mirror responsive grid templates for consistent layout at all breakpoints.
- **Layout + NavBar:** `Layout` component wraps all routes with `NavBar` + semantic `bg="surface.page"` + `minH="100vh"`. NavBar has 4 items (Shelf, Add, Streaks, Settings) with active route highlighting. Root path uses exact match; non-root uses `startsWith` prefix match. Icons-only on mobile, icons+labels on desktop.
- **Responsive grids:** Chakra's object syntax `{{ base: 3, md: 4 }}` for mobile-first breakpoints. MoodCheckIn emoji grid: 3 cols mobile / 4 desktop. StreakCenter milestones: 2 cols mobile / 3 desktop.
- **Dark mode (custom implementation):** Chakra v3 doesn't export `useColorMode`. Custom hook in `hooks/useColorMode.ts` uses CSS class toggling (`document.documentElement.classList.toggle("dark")`), `colorScheme` CSS property, localStorage persistence, and `prefers-color-scheme` system preference detection. Three-tier priority: explicit choice → system pref → light default.
- **Semantic tokens:** Theme defines role-based tokens (`surface.page`, `surface.card`, `surface.muted`, `surface.accent`, `surface.info`, `surface.warning`, `border.default`, `text.brand`, `accent.primary`) with `_light`/`_dark` variants. Components use tokens (`bg="surface.card"`) instead of hardcoded colors. Incremental adoption — unconverted components work in light mode, need migration for dark mode.
- **CORS middleware:** `CORSMiddleware` in `main.py` for split-domain Vercel + Railway deployment. Origins from `ALLOWED_ORIGINS` env var (comma-separated, defaults to `http://localhost:5173`). Must be added before routes are registered.
- **Configurable API URL:** `VITE_API_URL` env var in frontend `client.ts`. Empty string (default) = relative URL via Vite dev proxy. Full URL (e.g., `https://xxx.railway.app`) = direct cross-origin. Baked into build at compile time via `import.meta.env` — requires rebuild on change. `importBooks()` in `books.ts` also reads `VITE_API_URL` separately for `FormData` uploads.
- **Multi-stage frontend Docker build:** Stage 1 (builder) runs `npm ci` + `npm run build`. Stage 2 copies `dist/` to clean image with `serve@14` static server. `-s` flag enables SPA fallback. Reduces image from hundreds of MB to ~5 MB.
- **SPA routing on Vercel:** `frontend/vercel.json` rewrites `(.*)` to `/index.html`. Vercel checks for real files first, then applies rewrite. React Router reads URL client-side. Equivalent to Docker `serve -s` and Vite dev server's built-in SPA fallback.
- **Integration test hierarchy:** Unit (scoring, CSV) → service (mood, explanations) → pipeline (full ranking flow, 8 tests) → E2E (single user journey, 1 test) → performance (100-book benchmarks, 2 tests). Pipeline tests use shared helpers (`_add_book`, `_submit_mood`). E2E test covers import → add → mood → rank → finish → streak → re-rank → weight change → interaction verification.
- **Performance tests:** `time.perf_counter()` for monotonic high-resolution timing. 100-book ranked shelf must complete under 500ms; 100-book unranked shelf under 200ms. Books seeded via direct SQL (not API) to isolate ranking performance from import speed.
- **Auth boundary test:** Data-driven test iterates 11 protected endpoints, asserts all return 401 without auth header. Formatted assertion message (`f"{method} {path} should return 401"`) identifies which endpoint fails. Catches missing `Depends(verify_token)` on new routes.
- **Docker Compose build args vs. env vars:** Backend uses `environment` (runtime, read by `os.environ`). Frontend uses `build.args` (compile-time, baked into JS bundle by Vite). `${VAR:-default}` syntax provides fallbacks for zero-config `docker compose up`.

## Key Files

| File | Purpose |
|---|---|
| `backend/app/main.py` | FastAPI app, lifespan, CORS middleware, health check, router registration |
| `backend/app/config.py` | Pydantic Settings (env vars) |
| `backend/app/database.py` | Async SQLite connection, init_db, close_db |
| `backend/app/auth.py` | Bearer token verification dependency |
| `backend/app/routers/books.py` | Book CRUD REST endpoints + streak recording on book finish (returns BookUpdateResponse) |
| `backend/app/routers/import_router.py` | CSV import endpoint (preview + execute modes) |
| `backend/app/routers/mood.py` | Mood check-in endpoints (submit, latest, history) + explanation generation + streak recording |
| `backend/app/routers/ranking.py` | Ranking config GET/PUT endpoints |
| `backend/app/routers/explanations.py` | Explanation refresh endpoint (POST /api/v1/explanations/refresh) |
| `backend/app/routers/streaks.py` | Streak status + leaderboard endpoints (GET /api/v1/streaks, GET /api/v1/streaks/leaderboard) |
| `backend/app/services/book_service.py` | Book business logic, CRUD, search aggregation, ranked shelf orchestration, get_book_status (lightweight) |
| `backend/app/services/openlibrary.py` | Open Library async search client (primary source) |
| `backend/app/services/googlebooks.py` | Google Books async search client (fallback source) |
| `backend/app/services/import_service.py` | Import orchestration: matching, dedup, bulk insert |
| `backend/app/services/mood_service.py` | Claude mood interpretation, fallback, storage, history |
| `backend/app/services/ranking_engine.py` | Pure ranking function: 5 signals, weighted aggregation, sorting |
| `backend/app/services/ranking_config_service.py` | Ranking config CRUD with weight normalization |
| `backend/app/services/seed_service.py` | 15 curated seed books (classics, philosophy, cognitive science) |
| `backend/app/services/explanation_service.py` | Claude batch explanation generation, sentence truncation, SQLite caching (upsert) |
| `backend/app/services/streak_service.py` | Streak tracking, milestones, pace, leaderboard (record_activity, get_streak_status, calculate_pace, get_leaderboard) |
| `backend/app/services/interaction_service.py` | Logs book view/status-change interactions |
| `backend/app/models/book.py` | Pydantic models: BookCreate, BookUpdate, BookResponse, BookUpdateResponse, BookStatus, MilestoneInfo |
| `backend/app/models/streak.py` | Pydantic models: StreakUpdate, StreakStatus, MilestoneResponse, NextMilestone, ReadingPace, LeaderboardRecord, PersonalLeaderboard |
| `backend/app/models/import_models.py` | Pydantic models: MatchedBook, ImportPreview, ImportResult |
| `backend/app/models/mood.py` | Pydantic models: MoodCheckInRequest, MoodVector, MoodLogResponse, MilestoneInfo, MoodCheckInResponse |
| `backend/app/models/ranking.py` | Pydantic models: ScoreBreakdown, WeightedBreakdown, RankedBookResponse (+ explanation field), RankingConfig |
| `backend/app/models/explanation.py` | Pydantic models: BookExplanation, ExplanationResponse, ExplanationRefreshRequest/Response |
| `backend/app/utils/csv_parser.py` | Goodreads CSV parsing, BOM handling, shelf filtering |
| `backend/app/utils/mood_defaults.py` | Static emoji-to-mood fallback map (12 emojis + neutral) |
| `backend/app/utils/scoring.py` | Pure scoring functions: recency decay, priority normalization, tag/genre similarity |
| `backend/app/utils/tag_mood_map.py` | 35 tag-to-mood-vector mappings, centroid computation, cosine similarity |
| `backend/app/utils/milestones.py` | Milestone definitions (9 types) and pure detection function (check_milestones) |
| `backend/schema.sql` | Full database schema (8 tables, 4 indexes, 2 seed rows) |
| `backend/tests/conftest.py` | Shared test fixtures (in-memory DB, async HTTP client) |
| `backend/tests/test_books_integration.py` | 33 integration tests (CRUD, duplicates, tags, search, auth) |
| `backend/tests/test_import.py` | 13 import integration tests (preview, execute, dupes, edge cases) |
| `backend/tests/test_csv_parser.py` | 13 CSV parser unit tests (parsing, filtering, edge cases) |
| `backend/tests/test_mood.py` | 17 mood tests (fallback, Claude mock, API integration, auth) |
| `backend/tests/test_scoring.py` | 13 scoring function unit tests (recency, priority, tags, genres) |
| `backend/tests/test_tag_mood_map.py` | 9 tag-mood mapping tests (centroids, cosine similarity) |
| `backend/tests/test_ranking_config.py` | 5 ranking config tests (defaults, normalization, persistence, auth) |
| `backend/tests/test_ranking_engine.py` | 8 ranking engine tests (ordering, signals, breakdowns) |
| `backend/tests/test_ranked_shelf.py` | 5 ranked shelf integration tests (with/without mood, filters) |
| `backend/tests/test_explanations.py` | 23 explanation tests (truncation, batch generation, caching, upsert, refresh endpoint, auth) |
| `backend/tests/test_streaks.py` | 32 streak tests (milestones pure function, streak service, status, pace, leaderboard, API, mood/book integration) |
| `backend/tests/test_full_pipeline.py` | 8 pipeline integration tests (10-book ranking, mood rerank, weight effects, book finish + streak, auth boundary) |
| `backend/tests/test_e2e_flow.py` | 1 comprehensive E2E test (import → add → mood → rank → finish → streak → re-rank → weights → interactions) |
| `backend/tests/test_performance.py` | 2 performance benchmarks (100-book ranked shelf < 500ms, 100-book unranked < 200ms) |
| `backend/tests/fixtures/goodreads_sample.csv` | Sample Goodreads export (10 rows, mixed shelves) |
| `frontend/src/App.tsx` | React Router setup, Chakra provider, Layout wrapper, Toaster mount |
| `frontend/src/api/client.ts` | Typed fetch wrapper with auth, configurable `VITE_API_URL` for production |
| `frontend/src/api/books.ts` | Typed book API functions (searchBooks, addBook, getShelf, updateBook → BookUpdateResponse, refreshExplanations, importBooks with `VITE_API_URL`) |
| `frontend/src/api/mood.ts` | Typed mood API functions (submitMood, getLatestMood, getMoodHistory) |
| `frontend/src/api/ranking.ts` | Typed ranking config API functions (getRankingConfig, updateRankingConfig) |
| `frontend/src/api/streaks.ts` | Typed streak API functions (getStreakStatus, getLeaderboard) |
| `frontend/src/api/types.ts` | TypeScript types mirroring backend Pydantic models (+ streaks, milestones, leaderboard, pace types) |
| `frontend/src/pages/Dashboard.tsx` | Mood check-in, ranked shelf, streak widget, milestone celebration, streak-at-risk banner, error toasts |
| `frontend/src/pages/StreakCenter.tsx` | Full streak stats page: hero flame, responsive milestone grid, reading pace, personal leaderboard, skeleton loading |
| `frontend/src/pages/Settings.tsx` | Ranking weight sliders, half-life config, color mode toggle, skeleton loading |
| `frontend/src/pages/AddBook.tsx` | Tabbed view: debounced book search + import wizard |
| `frontend/src/pages/BookDetail.tsx` | Full book detail, status/priority editing, explanation card, score breakdown, milestone celebration on finish, skeleton loading |
| `frontend/src/components/BookCard.tsx` | Book card with rank badge, top factor, explanation display, score bar, cover, stars, semantic token bg |
| `frontend/src/components/ScoreBreakdown.tsx` | Recharts horizontal bar chart for 5 ranking signals |
| `frontend/src/components/WeightSliders.tsx` | 5 weight sliders + half-life slider + normalization preview |
| `frontend/src/components/ImportWizard.tsx` | 3-step import wizard (upload → preview → result) |
| `frontend/src/components/MoodCheckIn.tsx` | Responsive emoji grid (3 cols mobile / 4 desktop), optional text, submit with collapse animation |
| `frontend/src/components/StreakWidget.tsx` | Dashboard streak widget: flame with tier-based scaling, next milestone progress bar, pace stat |
| `frontend/src/components/MilestoneCelebration.tsx` | Full-screen celebration overlay with spring animations, auto-dismiss, staggered confetti |
| `frontend/src/components/NavBar.tsx` | Persistent top nav: ShelfLife brand, 4 route links, active route highlighting, responsive icons/labels |
| `frontend/src/components/Layout.tsx` | Wraps all routes with NavBar + semantic page background + min-height viewport |
| `frontend/src/components/Toaster.tsx` | Chakra v3 toast with render function pattern |
| `frontend/src/hooks/useDebounce.ts` | Generic debounce hook (300ms for search) |
| `frontend/src/hooks/useMood.ts` | Latest mood + history fetching with refetch |
| `frontend/src/hooks/useShelf.ts` | Shelf data fetching with ranked mode support, returns RankedBook[] |
| `frontend/src/hooks/useStreak.ts` | Streak status fetching with refetch callback |
| `frontend/src/hooks/useColorMode.ts` | Custom dark mode hook: CSS class toggle, localStorage, system preference detection |
| `frontend/src/utils/errorHandler.ts` | Centralized error-to-message mapping, `getErrorMessage()` + `showErrorToast()` |
| `frontend/src/theme/index.ts` | Chakra v3 design tokens + semantic tokens for light/dark mode |
| `docker-compose.yml` | Both services, health check, named volume, CORS + build args for production |
| `frontend/vercel.json` | SPA rewrite rule for React Router on Vercel static hosting |
| `frontend/Dockerfile` | Multi-stage production build: npm build → serve static dist |
| `.env.example` | All environment variables with defaults and documentation |
| `dev-docs/deploy.md` | Step-by-step Vercel + Railway deployment guide, troubleshooting, cost estimates |
| `.github/workflows/ci.yml` | Lint, format, typecheck, test for both services |

## Environment Variables

Defined in `.env.example`:

| Variable | Used By | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Backend | (empty — mood check-in uses static fallback, explanations skipped when unset) |
| `SHELFLIFE_API_TOKEN` | Backend + Frontend | `dev-token` |
| `DATABASE_URL` | Backend | `sqlite:///data/shelflife.db` |
| `LOG_LEVEL` | Backend | `INFO` |
| `GOOGLE_BOOKS_API_KEY` | Backend | (empty — works without, lower rate limits) |
| `ALLOWED_ORIGINS` | Backend | `http://localhost:5173` (comma-separated frontend URLs for CORS) |
| `VITE_API_TOKEN` | Frontend | (must match `SHELFLIFE_API_TOKEN`) |
| `VITE_API_URL` | Frontend | (empty — uses dev proxy; set to backend URL like `https://xxx.railway.app` for production) |
