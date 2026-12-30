# Project State - Movie Night

### Agent Rules
- Never run `git commit`, `git push`, or other git write commands. Leave all changes uncommitted so I can review and commit them myself.

### UI Design Reference

**Primary design concept:** `docs/design/concept.png`

Design direction:
- Dark navy/charcoal colour scheme.
- Blue primary action buttons (`+ Add Movie`, active nav & filter pills, pagination).
- Green watched status indicators.
- Rounded table surface with subtle borders.
- Movie poster thumbnails alongside movie titles and release years.
- Member avatars for `Added By`, `Watched By` (with `+N` overflow), and sidebar `Users Online`.

### Status: Ready for First Test Deployment (Stages 1–5 Complete)

- Consolidated into a two-service Docker Compose stack: `db` (`movienight_db`, Postgres 16) and `movienight` (single multi-stage container serving both FastAPI `/api/*` and the built Vue 3 SPA on host port `${PORT:-3001}`).
- `REQUIREMENTS.md` updated to **v2.5** (consolidated container deployment, `/api/config`, member-name search, theme/accent settings, rate limiting & security headers, `SECRET_KEY` startup guard, `DEBUG`-gated API docs).
- `README.md` updated with accurate `.env` setup requirements, consolidated URLs (`http://localhost:3001`), and `docker compose exec movienight pytest`.

#### Pre-Deployment & Manual E2E Testing Checklist
1. Copy `.env.example` to `.env` and set `SECRET_KEY` (`openssl rand -hex 32`), `POSTGRES_PASSWORD` (`openssl rand -hex 24`), `APP_BASE_URL`, and `CORS_ORIGINS` (for local test: `http://localhost:3001`). Optionally set `TMDB_API_KEY`, `PORT`, and branding variables.
   - Note: with `DEBUG=false` (the default), the app refuses to start with a placeholder `SECRET_KEY`, and `/api/docs` is disabled.
2. Start the stack:
   ```bash
   docker compose up -d --build
   ```
3. Open **http://localhost:3001** (health check: **http://localhost:3001/api/health**):
- [ ] Complete first-run **Setup** screen to create the admin account (confirm `/setup` redirects to `/movies` and cannot be revisited afterwards)
- [ ] Add movies manually (and via TMDB search if `TMDB_API_KEY` is configured in `.env`)
- [ ] Search movies by title, year, genre, and **Added By** member name
- [ ] Toggle `Watched` / `Not Watched` directly in the Shared Movie List table & verify filter pills (`All`, `Watched`, `Unwatched`) and counts update
- [ ] Open **Members**, generate an invite link, and register a second member in an incognito window
- [ ] Confirm independent watch status (Member A's watched status does not mark Member B watched)
- [ ] Test **1–10 blind ratings** (Member B cannot see Member A's score until Member B rates)
- [ ] Post, edit, and delete a 140-character review; log and remove a movie skip
- [ ] Update profile name, avatar color, password, notification preferences, **theme mode (Dark / Light / System)**, and **accent color** in **Settings**

#### Implemented & Rebuilt
- **Deployment & Repo Hygiene:**
  - Multi-stage root `Dockerfile` builds the Vue frontend (`node:20-alpine`) into `/app/static` and runs FastAPI/uvicorn (`python:3.12-slim`) executing `alembic upgrade head` on startup via `backend/start.sh`.
  - `docker-compose.yml` uses named volume `movienight_db_data`, Postgres 16 healthcheck, and a single `movienight` app container mapped to `${PORT:-3001}:8000` (no separate Nginx container or host port `8000`).
  - Renamed project references across the repo to **Movie Night**.
  - `.gitignore` ignores `data/` and runtime DB artifacts (`data/` is no longer tracked in git).
- **Backend (`backend/app/`):**
  - Unified FastAPI entrypoint (`app/main.py`) mounted under `/api`, plus static SPA serving when `/app/static` is present.
  - Production `SECRET_KEY` guard (blocks placeholder keys when `DEBUG=false`), `DEBUG`-gated `/api/docs` / `/api/redoc` / `/api/openapi.json`, security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and in-memory rate limiting (20 req / 60s per IP) on auth and invite validation endpoints.
  - Clean SQLModel schema (`users`, `user_settings`, `invites`, `movies`, `watch_statuses`, `ratings`, `reviews`, `skip_logs`) + Alembic `001_initial_schema`.
  - `bcrypt` password hashing + HS256 JWT auth + `get_current_user` / `require_admin` dependencies + heartbeat presence.
  - Async `httpx` TMDB search & import with graceful manual-entry fallback when `TMDB_API_KEY` is unconfigured.
  - Movie search matches title, original title, genres, release year, and `added_by` member display name.
  - Independent per-user `watch_statuses` (decoupled from ratings), 1–10 blind ratings enforced server-side, 140-character reviews, skip logs, and `GET /api/config` for runtime branding (`SIDEBAR_HEADING`, `MOVIE_LIST_HEADING`, `SIDEBAR_LOGO_URL`).
  - First-run `/setup` web screen (`POST /api/auth/setup`, locked once any user exists) and `pytest` API test suite (`backend/tests/test_api.py`).
- **Frontend (`frontend/src/`):**
  - Rebuilt to match `docs/design/concept.png`: dark navy 2-column `MainLayout` (`Movies`, `Members`, `Settings`, `Users Online`), compact Shared Movie List table with `AddMovieModal`, segmented filter pills with live counts, clickable `Watched`/`Not Watched` toggles, and pagination.
  - Dedicated `SetupView`, `LoginView`, `RegisterView` (invite token), `MovieDetailView` (1–10 blind ratings, 140-char reviews, skips), `MembersView` (with admin invite manager), `UserProfileView`, and `SettingsView` (including Dark/Light/System mode + 8 accent color themes).
  - Runtime branding headings/logo loaded from `/api/config`.

#### Next Steps (Stages 6–7)
- Stage 6: In-app / email notifications delivery
- Stage 7: PWA icons/service worker, automated frontend tests, production TLS & backup docs, optional spinning wheel picker
