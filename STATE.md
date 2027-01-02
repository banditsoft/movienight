# Project State - Movie Night

### Agent Rules
- Don't run any git commands unless explicitly asked to.
- Read documentation files when starting a new chat/task REQUIREMENTS.md and README.md
- Keep REQUIREMENTS.md up to date, dont make any changes to README.md unless explicitly asked to.

### Current Status
- Core application (auth, first-run `/setup`, invite-only registration, shared movie list, TMDB search/import with manual fallback, independent watch status with auto-mark-watched on rating, 1–10 blind ratings, 140-char reviews, skip logs, member profiles, theme/accent settings, `/api/config` branding) is complete and deployed on a public test server.
- Images are published to `ghcr.io/banditsoft/movienight:latest` via GitHub Actions on pushes to `main` and `v*` tags (and `:beta` on pushes to the `beta` branch).
- Primary UI reference: `docs/design/concept.png`.

### Remaining To-Do

#### Cleanup & Minor Polish
- [ ] Verify full end-to-end flows on the public test server (including TMDB import if configured in **Settings → Admin**)
- [x] Remove unused `frontend/src/stores/user.ts` and stale `frontend/src/README.md`
- [x] Add UI for editing movie metadata (admin-only modal in `MovieDetailView.vue`; `PUT /api/movies/{id}` restricted to admins and supports clearing optional fields)
- [x] Add basic admin user management (enable/disable user, permanently delete user with `Deleted User` placeholder via Alembic `007_nullable_owner_fks`, promote/demote admin role, single-use 24h password reset links)
- [x] Add `LICENSE` (GNU AGPLv3), migrate JWT library from `python-jose` to `PyJWT`, harden auth rate limiter (`X-Forwarded-For` trusted only from private/loopback proxy peers + bounded IP bucket eviction), run Docker container as non-root `appuser`, and remove stale `README.md.bak`
- [x] Clean up local ignored artifacts (`movienight.tar`, `data/db/`) when no longer needed

#### Notifications (Stage 6)
- [x] In-app notifications (`notifications` table, Alembic `003_notifications`, `/notifications` view, sidebar/mobile unread badges, triggers wired to `user_settings` toggles; blind-rating safe)
- [x] Optional PWA Web Push support (`push_subscriptions` table, VAPID env overrides, `pywebpush`, `/sw.js` service worker, Settings enable/disable/test controls)
- [x] Auto-generated persistent `SECRET_KEY` and VAPID key pair stored in PostgreSQL (`app_secrets`, Alembic `004_app_secrets`) when `.env` overrides are blank (lifespan startup hook uses `get_engine()`)
- [x] Run backend `pytest` and frontend typecheck/build in Docker or dev environment to verify the `beta` branch end-to-end
- [x] Verified in-app and Web Push notifications end-to-end on mobile and desktop (with auto-generated VAPID keys)
- [x] Optional SMTP relay support for invite links, 24h password reset links, and admin test email (configured in **Settings → Admin**, stdlib `smtplib`, `GET /api/admin/email/status`, `POST /api/admin/email/test`; requires an already-accessible mail relay and safely disables when host/from email is blank)
- [x] Dedicated **Settings → Admin** tab with DB-backed runtime settings (Branding, SMTP, TMDB key, VAPID contact email, 30-day default session duration + **Log Out All Sessions**, Backup & Restore, Picker settings); `smtp_password` and `tmdb_api_key` masked in API/UI and excluded from JSON backups; minimal 3-key `.env` (`POSTGRES_PASSWORD`, `APP_BASE_URL`, `PORT`)
- [ ] Optional: email notification delivery for new movies/ratings/reviews (not yet implemented)

#### Finalisation & Extras (Future)
- [x] JSON database backup & restore (admin-only export/import in **Settings → Admin → Backup & Restore** with security warning, one-time DR restore on `/setup`, `python -m app.cli.backup` CLI hook, and `README.md` docs; includes `app_secrets` excluding `smtp_password`/`tmdb_api_key`, atomic transaction, Postgres sequence reset)
- [x] PWA icons (`frontend/public/manifest.json`, `frontend/public/icons/*`, `apple-touch-icon.png`)
- [ ] Service worker offline caching / full offline support
- [ ] Automated frontend tests and CI check job (typecheck, build, `pytest`) before publishing Docker images
- [x] Movie Night Picker (`/picker`, Alembic `005_movie_picker`, realtime WebSocket nomination poll with explicit join, ready auto-spin, persistent last group winner & history, solo quick spin mode, admin max-nominations setting & history cleanup)
