# Project State - Movie Night

### Agent Rules
- Never run `git commit`, `git push`, or other git write commands. Leave all changes uncommitted so I can review and commit them myself.

### Current Status
- Core application (auth, first-run `/setup`, invite-only registration, shared movie list, TMDB search/import with manual fallback, independent watch status with auto-mark-watched on rating, 1–10 blind ratings, 140-char reviews, skip logs, member profiles, theme/accent settings, `/api/config` branding) is complete and deployed on a public test server.
- Images are published to `ghcr.io/handling2967/movienight:latest` via GitHub Actions on pushes to `main` and `v*` tags.
- Primary UI reference: `docs/design/concept.png`.

### Remaining To-Do

#### Cleanup & Minor Polish
- [ ] Verify full end-to-end flows on the public test server (including TMDB import if `TMDB_API_KEY` is set)
- [ ] Remove unused `frontend/src/stores/user.ts` and stale `frontend/src/README.md`
- [ ] Add UI for editing movie metadata (`PUT /api/movies/{id}` already exists on backend)
- [ ] Add basic admin user management (deactivate/reactivate user, admin password reset)
- [ ] Clean up local ignored artifacts (`movienight.tar`, `data/db/`) when no longer needed

#### Notifications (Future)
- [ ] In-app / email notifications delivery wired to existing `user_settings` toggles

#### Finalisation & Extras (Future)
- [ ] PWA icons (`frontend/public/manifest.json`) and service worker / offline support
- [ ] Automated frontend tests and CI check job (typecheck, build, `pytest`) before publishing Docker images
- [ ] Production backup & restore documentation (`pg_dump` / `pg_restore` for `movienight_db_data`)
- [ ] Optional movie picker / spinning wheel and rating stats
