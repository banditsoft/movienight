# Installation & Technical Guide

This guide covers deploying **Movie Night** with Docker, configuring optional integrations, backing up and restoring data, running tests, and technical notes.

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

3. **Create the initial Server Admin account (first-run setup):**
   Open **http://localhost:3001** in your browser. When no accounts exist yet, the app automatically redirects to the **First-Run Setup** page to create the initial Server Admin account and first group, then signs you straight in. The setup page permanently locks as soon as the first user is created.

4. **Configure optional server integrations & group branding:**
   - **Settings → Server Admin:** Manage **Groups** and **Server Users**, add a **TMDB API key** and **VAPID contact email** under **Integrations**, configure an accessible **SMTP relay** under **Email (SMTP)** (for emailing invites and password reset links), and manage **Sessions** (expiry duration + **Log Out All Sessions**) and **Backup & Restore**.
   - **Settings → Group:** Group Admins can customize the group name and upload an optional **Group Logo** (PNG/JPG/WebP up to 2 MB, auto-resized to 128×128 px, with **None / Light / Dark** backing options) under **Branding**, configure **Feature Film** nomination limits, and export/import the group's movie list.

5. **Invite members:**
   Open **Members** and generate single-use invite links for friends. When SMTP is configured, invites with an email address are emailed automatically (with `Emailed` / `Not emailed` status badges and a **Resend** action); existing server users invited to another group also receive an in-app notification to join in one click.

## Backup & Restore

> **Security note:** Full database backup files contain sensitive data including password hashes, invites, push subscriptions, and auto-generated server secrets (`SECRET_KEY` and VAPID keys). External credentials (`smtp_password`, `tmdb_api_key`) are excluded from JSON exports. Store backups in a secure location with restricted permissions.

### In-App (Recommended)

- **Full server backup / restore (Server Admin):** Download a versioned JSON backup of all tables (including uploaded group logos) or upload one to overwrite the database under **Settings → Server Admin → Backup & Restore**.
- **Per-group movie list transfer (Group Admin):** Export or import a single group's movies (skipping duplicate titles) under **Settings → Group → Export & Import**.
- **Disaster recovery (fresh instance):** On a brand-new database before creating any account, click **Restore from Backup (.json)** on the initial `/setup` screen.

### CLI Backup (JSON Format)

Run directly from your `docker-compose.yml` directory to produce the same JSON backup file used by **Settings** and **`/setup`**:

```bash
docker compose exec -T movienight python -m app.cli.backup > /path/to/backups/movienight-backup-$(date -u +%Y%m%d-%H%M%S).json
```

## Running Tests

Backend test suite:
```bash
docker compose run --rm -v "$(pwd)/backend/tests:/app/tests:ro" movienight pytest
```

Frontend typecheck & build check:
```bash
cd frontend && npm run typecheck && npm run build
```

## Technical Notes

- Port `3001` is mapped by default (`${PORT:-3001}:8000`) because port `3000` is reserved on the host. When placing behind a reverse proxy (e.g., Nginx Proxy Manager), point it to `http://<server-ip>:<PORT>` from the host, or `http://movienight:8000` if connecting internally over a shared Docker network.
- Database data (including uploaded group logos) is stored in the Docker named volume `movienight_db_data` (no extra uploads volume required).
- FastAPI serves both `/api/*` and the compiled Vue SPA from the single `movienight` container, with basic security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) and in-memory rate limiting (20 req / 60s per IP on login, register, setup, password reset, and invite validation).
- Remaining future items (optional email notification delivery for new movies/ratings/reviews, PWA offline caching) are tracked in [`REQUIREMENTS.md`](../REQUIREMENTS.md).
