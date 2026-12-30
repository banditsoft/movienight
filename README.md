# Movie Night

A self-hosted private movie club web application for tracking a shared movie list, independent watched status, 1–10 blind ratings, short reviews (140 chars), and skip logs.

## Tech Stack

- **Backend:** FastAPI, SQLModel, SQLAlchemy, Alembic, PostgreSQL, `httpx` (TMDB v3), `bcrypt`, JWT (`python-jose`)
- **Frontend:** Vue 3, TypeScript, Pinia, Vue Router, Tailwind CSS, Axios, Lucide Icons
- **Deployment:** Docker Compose (`postgres:16-alpine`, FastAPI, Nginx)

## Quick Start (Docker)

1. **Configure environment (optional for local dev):**
   ```bash
   cp .env.example .env
   # Optionally set TMDB_API_KEY, SECRET_KEY, and POSTGRES_PASSWORD
   ```

2. **Build and start the stack:**
   ```bash
   docker compose up -d --build
   ```
   - **Frontend:** http://localhost:3001
   - **Backend API & Docs:** http://localhost:8000/api/docs
   - **Health check:** http://localhost:8000/api/health

3. **Create the initial admin account (first-run setup):**
   Open **http://localhost:3001** in your browser. When no accounts exist yet, the app automatically redirects to the **First-Run Setup** page to create the admin account and signs you straight in. The setup page permanently locks as soon as the first user is created.

4. **Invite club members:**
   Open **Members** and generate single-use invite links for friends.

## Core Features (Stages 1–5)

- **Invite-only authentication:** bcrypt password hashing, JWT bearer auth, admin invite creation/validation/revocation
- **Shared Movie List:** Search TMDB (or add manually if `TMDB_API_KEY` is unset), search & filter (`All` / `Watched` / `Unwatched`), pagination, `Added By` and `Watched By` avatar indicators
- **Independent watched status:** Toggling `Watched` / `Not Watched` only updates your status — decoupled from ratings
- **1–10 Blind ratings:** Server-side enforcement hides other members' scores and the average until you submit your own rating
- **140-character reviews:** One per member per movie, with create/edit/delete
- **Skip logs:** Record skipped movies with optional short reason
- **Live presence:** Sidebar **Users Online** count powered by authenticated heartbeats
- **Member profiles & settings:** Activity stats, avatar color, display name, password change, notification preference toggles

## Running Tests

```bash
docker compose exec backend pytest
```

Frontend typecheck & build check:
```bash
cd frontend && npm run typecheck && npm run build
```

## Notes

- Port `3001` is mapped for the frontend because port `3000` is reserved on the host.
- Database data is stored in the Docker named volume `movienight_db_data` (not inside the repo).
- `REQUIREMENTS.md` remains frozen as the project specification; Stage 6–7 items (notifications delivery, Groups/Events/RSVP, PWA service worker, spinning wheel) are deferred.
