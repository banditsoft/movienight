# Project State - Movie Night

### Agent Rules
- Don't run any git commands unless explicitly asked to.
- Read documentation files when starting a new chat/task REQUIREMENTS.md and README.md
- Keep REQUIREMENTS.md up to date, dont make any changes to README.md unless explicitly asked to.

### Current Status
- Core application (auth, first-run `/setup`, multi-group isolation, invite-only registration, Watchlist & Suggest a Film, TMDB search/import with manual fallback, independent watch status with auto-mark-watched on rating, 1–10 blind ratings, 140-char reviews, skip logs, group-scoped member profiles, theme/custom-accent settings, fixed `Movie Night` app branding + optional per-group uploaded logos, Feature Film picker, notifications, and Android companion app) is complete.
- Images are published to `ghcr.io/banditsoft/movienight:latest` via GitHub Actions on pushes to `main` and `v*` tags (and `:beta` on pushes to the `beta` branch).
- Primary UI reference: `docs/design/concept.png`.

### Remaining To-Do

#### Cleanup & Polish
- [ ] Verify full end-to-end flows on the public test server (including TMDB import and SMTP delivery in **Settings → Server Admin**)
- [x] Remove unused `frontend/src/stores/user.ts` and stale `frontend/src/README.md`
- [x] Add UI for editing movie metadata (admin-only modal in `MovieDetailView.vue`; `PUT /api/movies/{id}` restricted to admins and supports clearing optional fields)
- [x] Add admin user management (enable/disable user, permanently delete user with `Deleted User` placeholder via Alembic `007_nullable_owner_fks`, promote/demote Server Admin role, single-use 24h password reset links)
- [x] Add `LICENSE` (GNU AGPLv3), migrate JWT library from `python-jose` to `PyJWT`, harden auth rate limiter (`X-Forwarded-For` trusted only from private/loopback proxy peers + bounded IP bucket eviction), run Docker container as non-root `appuser`, and remove stale `README.md.bak`
- [x] Clean up local ignored artifacts (`movienight.tar`, `data/db/`) when no longer needed

#### Multi-Group, Settings UX, Branding & Invites
- [x] Multi-group (multi-tenant) support (`groups` and `group_members` tables, Alembic `008_multi_group`, strict per-group isolation for watchlists/members/invites/picker/notifications, Group Admin vs. Server Admin roles, sidebar & mobile group switcher)
- [x] Redesigned responsive Settings UI: desktop top scope pills (`Account | Group | Server Admin`) with filtered sticky sidebar, mobile drill-down menu (`?section=...`), modular components under `frontend/src/components/settings/`, `+ New Group` modal, and mobile card views for Groups and Server Users
- [x] Fixed **Movie Night** app branding (top-left sidebar, mobile top bar, auth screens), **Watchlist** heading with **Suggest a Film** / **Suggested By** copy, and per-group **Branding** moved to **Settings → Group → Branding**
- [x] Upload-only per-group logos (`POST`/`DELETE /api/groups/{id}/logo`, `Pillow` validation/resizing to 128×128 WebP/PNG, 2 MB limit, SVG blocked, Alembic `009_group_logo_text`), optional `None` / `Light` / `Dark` logo backing tiles (Alembic `010_group_logo_bg`), and side-by-side Dark/Light header preview
- [x] Persisted invite email status (`invites.email_sent_at`, Alembic `011_invite_email_sent_at`, `Emailed` / `Not emailed` badges), `POST /api/invites/{id}/resend`, tailored email templates for new vs. existing accounts, simplified banner-free `/login` and `/register` invite flows, and automatic in-app + push `group_invite` notifications for existing users

#### Notifications & Android Companion
- [x] In-app notifications (`notifications` table, Alembic `003_notifications`, `/notifications` view, sidebar/mobile unread badges, triggers wired to `user_settings` toggles; blind-rating safe)
- [x] Optional PWA Web Push support (`push_subscriptions` table, VAPID env overrides, `pywebpush`, `/sw.js` service worker, Settings enable/disable/test controls)
- [x] Auto-generated persistent `SECRET_KEY` and VAPID key pair stored in PostgreSQL (`app_secrets`, Alembic `004_app_secrets`) when `.env` overrides are blank (lifespan startup hook uses `get_engine()`)
- [x] Companion Android thin WebView + `WorkManager` background notification app (`android/`, automated APK builds via GitHub Actions)
- [x] Optional SMTP relay support for invite links, 24h password reset links, forgot-password flow, and admin test email (configured in **Settings → Server Admin → Email (SMTP)**)
- [x] DB-backed runtime settings in **Settings → Server Admin** (SMTP, TMDB key, VAPID contact email, 30-day default session duration + **Log Out All Sessions**, Backup & Restore); `smtp_password` and `tmdb_api_key` masked in API/UI and excluded from JSON backups; minimal 3-key `.env` (`POSTGRES_PASSWORD`, `APP_BASE_URL`, `PORT`)
- [ ] Optional: email notification delivery for new movies/ratings/reviews (not yet implemented)

#### Finalisation & Extras (Future)
- [x] JSON database backup & restore (Server Admin full export/import in **Settings → Server Admin → Backup & Restore**, Group Admin movie list export/import in **Settings → Group → Export & Import**, one-time DR restore on `/setup`, and `python -m app.cli.backup` CLI hook)
- [x] PWA icons (`frontend/public/manifest.json`, `frontend/public/icons/*`, `apple-touch-icon.png`)
- [x] Feature Film (`/picker`, Alembic `005_movie_picker`, realtime WebSocket nomination poll with explicit join, synchronized vintage 35mm cinema projector with curtains, SMPTE `8 → 2` countdown, `1s` blackout, and focus-pull reveal, always-on film grain/strobe, responsive screen-only mobile layout, persistent last group winner & history, solo mode with `reels queued` badge, per-group max-nominations setting & history cleanup)
- [ ] Service worker offline caching / full offline support
- [ ] Automated frontend tests and CI check job (typecheck, build, `pytest`) before publishing Docker images
