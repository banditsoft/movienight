# Movie Night

> **Status: Beta** — This project is actively being developed and tested. Core features are working, though breaking changes and rough edges may still occur.

A self-hosted app for you and your friends to run a movie club together. Build a shared watchlist, keep track of what you've seen, leave quick ratings and short reviews without spoiling anyone else's opinion, and easily keep track of what to watch next.

## Core Features

- **Private & invite-only:** Keep your club just for friends with simple one-time invite links.
- **Simple admin tools:** Enable, disable, or permanently delete member accounts (removing their activity and showing **Deleted User** on retained records), grant or remove admin access, and generate single-use 24-hour password reset links from the **Members** page.
- **Shared movie list:** Search for movies online to automatically pull in posters and details (or add them yourself), filter by watched or unwatched, and search by title, genre, year, or who added it.
- **Your own watch history:** Mark movies as watched or unwatched anytime — it only updates your list, not anyone else's.
- **Spoiler-free ratings:** Rate movies from 1 to 10 without seeing everyone else's scores or the group average until you've rated it yourself.
- **Quick reviews:** Share a short, punchy thought (up to 140 characters) for each movie, and edit or delete it whenever you like.
- **Skip tracking:** Not in the mood for one? Mark it as skipped with an optional quick note.
- **See who's around:** Check who's currently online right in the sidebar.
- **Personalize your look:** Update your display name and avatar color, switch between light, dark, or system themes, and pick from 8 accent colors.

## Quick Start (Docker)

1. **Configure environment:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` before starting the stack:
   - **`POSTGRES_PASSWORD`** — generate with `openssl rand -hex 24`.
   - **`APP_BASE_URL`** — set to the URL where members access the app, used for invite and password reset links (for local testing: `http://localhost:3001`).
   - **`PORT`** *(optional, default `3001`)* — host port exposed by the `movienight` container.

2. **Start the stack:**
   ```bash
   docker compose up -d
   ```
   Database migrations run automatically on startup. The default compose file pulls the prebuilt image from `ghcr.io/banditsoft/movienight:latest`.
   - **App:** http://localhost:3001 (or `http://localhost:<PORT>`)
   - **Health check:** http://localhost:3001/api/health

3. **Create the initial admin account (first-run setup):**
   Open **http://localhost:3001** in your browser. When no accounts exist yet, the app automatically redirects to the **First-Run Setup** page to create the admin account and signs you straight in. The setup page permanently locks as soon as the first user is created.

4. **Configure optional integrations (after first run):**
   Open **Settings → Admin** to add your **TMDB API key** (for movie search and metadata import), and optionally set branding, an accessible **SMTP relay** (for emailing invites and password reset links), your **VAPID contact email**, and session duration (**Log Out All Sessions**).

5. **Invite club members:**
   Open **Members** and generate single-use invite links for friends.

## Backup & Restore

> **Security note:** Backup files contain sensitive data including password hashes, invites, push subscriptions, and auto-generated server secrets (`SECRET_KEY` and VAPID keys). External credentials (`smtp_password`, `tmdb_api_key`) are excluded from JSON exports. Store backups in a secure location with restricted permissions.

### In-App (Recommended)

- **Export / Restore (existing instance):** Admins can download a versioned JSON backup or upload one to overwrite the database under **Settings → Admin → Backup & Restore**.
- **Disaster recovery (fresh instance):** On a brand-new database before creating any account, click **Restore from Backup (.json)** on the initial `/setup` screen.

### CLI Backup (JSON Format)

Run directly from your `docker-compose.yml` directory to produce the same JSON backup file used by **Settings** and **`/setup`**:

```bash
docker compose exec -T movienight python -m app.cli.backup > /path/to/backups/movienight-backup-$(date -u +%Y%m%d-%H%M%S).json
```

## Running Tests

```bash
docker compose run --rm -v "$(pwd)/backend/tests:/app/tests:ro" movienight pytest
```

Frontend typecheck & build check:
```bash
cd frontend && npm run typecheck && npm run build
```

## Notes

- Port `3001` is mapped by default (`${PORT:-3001}:8000`) because port `3000` is reserved on the host. When placing behind a reverse proxy (e.g., Nginx Proxy Manager), point it to `http://<server-ip>:<PORT>` from the host, or `http://movienight:8000` if connecting internally over a shared Docker network.
- Database data is stored in the Docker named volume `movienight_db_data` (not inside the repo).
- FastAPI serves both `/api/*` and the compiled Vue SPA from the single `movienight` container, with basic security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) and in-memory rate limiting (20 req / 60s per IP on login, register, setup, password reset, and invite validation).
- Stage 6–7 items (optional email notification delivery, PWA offline caching) are deferred; see `REQUIREMENTS.md` for details.

## Tech Stack

- **Backend:** FastAPI, SQLModel, SQLAlchemy, Alembic, PostgreSQL, `httpx` (TMDB v3), `bcrypt`, JWT (`python-jose`)
- **Frontend:** Vue 3, TypeScript, Pinia, Vue Router, Tailwind CSS, Axios, Lucide Icons
- **Deployment:** Docker Compose (`postgres:16-alpine` + single `movienight` container serving FastAPI and the built Vue 3 SPA)
