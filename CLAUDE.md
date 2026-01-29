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

Phase 5 complete (Ranking Engine). Multi-signal ranking engine dynamically reorders the shelf based on mood match (cosine similarity), recency (exponential decay), priority, tag similarity (Jaccard), and genre diversity penalty. Configurable weights with auto-normalization via Settings page. Score breakdown chart on book detail. Framer Motion animated reordering on mood change. Seed library endpoint for sample data (15 curated books). 135 backend tests passing. Phases 6+ not started.

Spec: `dev-docs/spec.md` | Plan: `dev-docs/plan.md` | Learnings: `dev-docs/key-learnings.md` | Progress: `dev-docs/progress.md`

## Tech Stack

- **Backend:** FastAPI, Python 3.12+, Pydantic v2, aiosqlite, httpx, anthropic SDK
- **Frontend:** React 18, TypeScript, Vite, Chakra UI v3, Framer Motion, Recharts, React Router
- **Database:** SQLite (schema in `backend/schema.sql`, no migration framework — idempotent `CREATE TABLE IF NOT EXISTS`)
- **Package management:** uv (Python), npm (Node)
- **Infrastructure:** Docker Compose, GitHub Actions CI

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
uv run pytest -v                          # 135 tests (auth, DB, API clients, integration, CSV import, mood, ranking)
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
- **Database:** Single connection managed in `app/database.py`. Foreign keys enabled via pragma. WAL journal mode. Schema runs on every startup (idempotent). Tests use in-memory SQLite via `init_db(connection=conn)`.
- **Config:** `app/config.py` uses `pydantic-settings` BaseSettings. Fields auto-map to uppercase env vars. Defaults allow running without `.env`.
- **API client:** `frontend/src/api/client.ts` exports `apiFetch<T>()` generic wrapper. Injects auth header automatically. Throws typed `ApiError` on failure (carries `status` and `code` fields).
- **Frontend theming:** Chakra v3 system in `src/theme/index.ts`. Colors: cream `#FFF8F0`, navy `#1B2A4A`, amber `#D4A574`.
- **API proxy:** Vite dev server proxies `/api` requests to `localhost:8000`.
- **Service layer:** Business logic lives in `app/services/` — router handlers are thin wrappers. Services own DB queries, validation (duplicates, tag normalization), and interaction logging.
- **External API clients:** `app/services/openlibrary.py` (primary) and `app/services/googlebooks.py` (fallback when < 3 OL results). Both use `httpx.AsyncClient` with 5s timeout, return dataclasses. Mocked in tests via `unittest.mock.patch` at the import boundary.
- **Pydantic vs dataclasses:** Pydantic `BaseModel` for API request/response boundaries (validation, serialization). Plain `@dataclass` for internal data transfer (API client results).
- **Tag normalization:** `_normalize_tags()` — lowercase, strip, deduplicate, cap at 20. Runs on both create and update.
- **Duplicate detection:** Two-level check before insert: (1) `open_library_key` match, (2) case-insensitive `title + author` match. Returns 409 on duplicate.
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

## Key Files

| File | Purpose |
|---|---|
| `backend/app/main.py` | FastAPI app, lifespan, health check, router registration |
| `backend/app/config.py` | Pydantic Settings (env vars) |
| `backend/app/database.py` | Async SQLite connection, init_db, close_db |
| `backend/app/auth.py` | Bearer token verification dependency |
| `backend/app/routers/books.py` | Book CRUD REST endpoints (search, create, get, update, delete) |
| `backend/app/routers/import_router.py` | CSV import endpoint (preview + execute modes) |
| `backend/app/routers/mood.py` | Mood check-in endpoints (submit, latest, history) |
| `backend/app/routers/ranking.py` | Ranking config GET/PUT endpoints |
| `backend/app/services/book_service.py` | Book business logic, CRUD, search aggregation, ranked shelf orchestration |
| `backend/app/services/openlibrary.py` | Open Library async search client (primary source) |
| `backend/app/services/googlebooks.py` | Google Books async search client (fallback source) |
| `backend/app/services/import_service.py` | Import orchestration: matching, dedup, bulk insert |
| `backend/app/services/mood_service.py` | Claude mood interpretation, fallback, storage, history |
| `backend/app/services/ranking_engine.py` | Pure ranking function: 5 signals, weighted aggregation, sorting |
| `backend/app/services/ranking_config_service.py` | Ranking config CRUD with weight normalization |
| `backend/app/services/seed_service.py` | 15 curated seed books (classics, philosophy, cognitive science) |
| `backend/app/services/interaction_service.py` | Logs book view/status-change interactions |
| `backend/app/models/book.py` | Pydantic models: BookCreate, BookUpdate, BookResponse, BookStatus |
| `backend/app/models/import_models.py` | Pydantic models: MatchedBook, ImportPreview, ImportResult |
| `backend/app/models/mood.py` | Pydantic models: MoodCheckInRequest, MoodVector, MoodLogResponse |
| `backend/app/models/ranking.py` | Pydantic models: ScoreBreakdown, WeightedBreakdown, RankedBookResponse, RankingConfig |
| `backend/app/utils/csv_parser.py` | Goodreads CSV parsing, BOM handling, shelf filtering |
| `backend/app/utils/mood_defaults.py` | Static emoji-to-mood fallback map (12 emojis + neutral) |
| `backend/app/utils/scoring.py` | Pure scoring functions: recency decay, priority normalization, tag/genre similarity |
| `backend/app/utils/tag_mood_map.py` | 35 tag-to-mood-vector mappings, centroid computation, cosine similarity |
| `backend/schema.sql` | Full database schema (8 tables, 4 indexes, seed data) |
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
| `backend/tests/fixtures/goodreads_sample.csv` | Sample Goodreads export (10 rows, mixed shelves) |
| `frontend/src/App.tsx` | React Router setup, Chakra provider, Toaster mount |
| `frontend/src/api/client.ts` | Typed fetch wrapper with auth |
| `frontend/src/api/books.ts` | Typed book API functions (searchBooks, addBook, getShelf, etc.) |
| `frontend/src/api/mood.ts` | Typed mood API functions (submitMood, getLatestMood, getMoodHistory) |
| `frontend/src/api/ranking.ts` | Typed ranking config API functions (getRankingConfig, updateRankingConfig) |
| `frontend/src/api/types.ts` | TypeScript types mirroring backend Pydantic models |
| `frontend/src/pages/Dashboard.tsx` | Mood check-in, ranked shelf with animated reordering, status tabs |
| `frontend/src/pages/Settings.tsx` | Ranking weight sliders, half-life config, save/reset |
| `frontend/src/pages/AddBook.tsx` | Tabbed view: debounced book search + import wizard |
| `frontend/src/pages/BookDetail.tsx` | Full book detail, status/priority editing, score breakdown chart, delete |
| `frontend/src/components/BookCard.tsx` | Book card with rank badge, top factor, score bar, cover, stars |
| `frontend/src/components/ScoreBreakdown.tsx` | Recharts horizontal bar chart for 5 ranking signals |
| `frontend/src/components/WeightSliders.tsx` | 5 weight sliders + half-life slider + normalization preview |
| `frontend/src/components/ImportWizard.tsx` | 3-step import wizard (upload → preview → result) |
| `frontend/src/components/MoodCheckIn.tsx` | Emoji grid, optional text, submit with collapse animation |
| `frontend/src/components/Toaster.tsx` | Chakra v3 toast with render function pattern |
| `frontend/src/hooks/useDebounce.ts` | Generic debounce hook (300ms for search) |
| `frontend/src/hooks/useMood.ts` | Latest mood + history fetching with refetch |
| `frontend/src/hooks/useShelf.ts` | Shelf data fetching with ranked mode support, returns RankedBook[] |
| `frontend/src/theme/index.ts` | Chakra v3 design tokens |
| `docker-compose.yml` | Both services, health check, named volume |
| `.github/workflows/ci.yml` | Lint, format, typecheck, test for both services |

## Environment Variables

Defined in `.env.example`:

| Variable | Used By | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Backend | (empty — mood check-in uses static fallback when unset) |
| `SHELFLIFE_API_TOKEN` | Backend + Frontend | `dev-token` |
| `DATABASE_URL` | Backend | `sqlite:///data/shelflife.db` |
| `LOG_LEVEL` | Backend | `INFO` |
| `GOOGLE_BOOKS_API_KEY` | Backend | (empty — works without, lower rate limits) |
| `VITE_API_TOKEN` | Frontend | (must match `SHELFLIFE_API_TOKEN`) |
