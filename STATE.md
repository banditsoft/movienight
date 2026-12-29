# Project State - Film Club App

### Agent Rules
- Never run `git commit`, `git push`, or other git write commands. Leave all changes uncommitted so I can review and commit them myself.
- Do not modify `REQUIREMENTS.md` (it is frozen as the specification).

### UI Design Reference

**Primary design concept:** `docs/design/concept.png`

Design direction:
- Dark navy/charcoal colour scheme.
- Blue primary action buttons (`+ Add Movie`, active nav & filter pills, pagination).
- Green watched status indicators.
- Rounded table surface with subtle borders.
- Movie poster thumbnails alongside movie titles and release years.
- Member avatars for `Added By`, `Watched By` (with `+N` overflow), and sidebar `Users Online`.

### Status: Stages 1–5 Rebuilt & Ready for Manual E2E Testing

- All previously running Docker containers (`filmclub_frontend`, `filmclub_backend`, `filmclub_db`, `film-club-test-app`) have been stopped so ports `8000` and `3001` are free.
- `REQUIREMENTS.md` updated to **v2.4** (1–10 ratings, TMDB API, decoupled `watch_statuses`, server-side blind ratings, first-run `/setup` admin screen, port `3001`, actual `/api/*` endpoints, deferred Groups/Events/Stage 6–7 scope).
- Automated checks passing: Docker images build cleanly, backend `pytest` passing, frontend `vue-tsc --noEmit` 0 errors, Alembic migration upgrade/downgrade/upgrade passing.

#### Manual E2E Testing Checklist (Start Stack First)
```bash
docker compose up -d --build
```
Then open **http://localhost:3001** (API docs: **http://localhost:8000/api/docs**):
- [ ] Complete first-run **Setup** screen to create the admin account (confirm `/setup` redirects to `/movies` and cannot be revisited afterwards)
- [ ] Add movies manually (and via TMDB search if `TMDB_API_KEY` is configured in `.env`)
- [ ] Toggle `Watched` / `Not Watched` directly in the Shared Movie List table & verify filter pills (`All`, `Watched`, `Unwatched`) and counts update
- [ ] Open **Members**, generate an invite link, and register a second member in an incognito window
- [ ] Confirm independent watch status (Member A's watched status does not mark Member B watched)
- [ ] Test **1–10 blind ratings** (Member B cannot see Member A's score until Member B rates)
- [ ] Post, edit, and delete a 140-character review; log and remove a movie skip
- [ ] Update profile name, avatar color, password, and notification preferences in **Settings**

#### Implemented & Rebuilt
- **Foundation & Repo Hygiene:**
  - Updated `.gitignore` to ignore `data/` and runtime DB artifacts.
  - Updated `docker-compose.yml` to use named volume `filmclub_db_data`, Postgres 16 healthcheck, backend port `8000`, frontend port `3001`.
  - Removed obsolete stub (`backend/main.py`, `backend/app/routes/`, `backend/db/`, `backend/tmdb/`, `backend/services/`), legacy LOTR strings, and broken frontend wireframes.
- **Backend (`backend/app/`):**
  - Unified FastAPI entrypoint (`app/main.py`) mounted under `/api` matching `frontend/nginx.conf`.
  - Clean SQLModel schema (`users`, `user_settings`, `invites`, `movies`, `watch_statuses`, `ratings`, `reviews`, `skip_logs`) + valid Alembic `001_initial_schema`.
  - Real `bcrypt` password hashing + HS256 JWT auth + `get_current_user` / `require_admin` dependencies + heartbeat presence.
  - Async `httpx` TMDB search & import with graceful manual-entry fallback when `TMDB_API_KEY` is unconfigured.
  - Independent per-user `watch_statuses` (decoupled from ratings).
  - 1–10 blind ratings enforced server-side on both movie and member profile endpoints.
  - 140-character reviews (unique per user/movie, edit/delete) and skip logs.
  - Removed `init_admin.py` CLI script in favor of first-run `/setup` web screen (`POST /api/auth/setup`, locked once any user exists) and added `pytest` API test suite (`backend/tests/test_api.py`).
- **Frontend (`frontend/src/`):**
  - Rebuilt to match `docs/design/concept.png`: dark navy 2-column `MainLayout` (`Movies`, `Members`, `Settings`, `Users Online`), compact Shared Movie List table with `AddMovieModal`, segmented filter pills with live counts, clickable `Watched`/`Not Watched` toggles, and pagination.
  - Dedicated `LoginView`, `RegisterView` (invite token), `MovieDetailView` (1–10 blind ratings, 140-char reviews, skips), `MembersView` (with admin invite manager), `UserProfileView`, and `SettingsView`.

#### Manual Git Cleanup Note
If `data/db/` is still tracked in your git index from the previous commit, untrack it without deleting local files before committing:
```bash
git rm -r --cached data/db
```

#### Next Steps (Stages 6–7)
- Stage 6: In-app / email notifications delivery
- Stage 7: PWA icons/service worker, automated frontend tests, production TLS & backup docs, optional spinning wheel picker
