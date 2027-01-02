# Movie Night
## Project Requirements and Technical Specification

**Document version:** 3.0
**Last updated:** 3 January 2027

---

**Project type:** Self-hosted private multi-group movie club application  
**Platforms:** Web, mobile PWA, and companion Android WebView app  
**Development approach:** Incremental development

---

# Table of Contents

1. [Core Entities](#core-entities)
2. [User Management](#user-management)
3. [Authentication & Authorization](#authentication--authorization)
4. [Admin & Group Administration](#admin--group-administration)
5. [Watchlist & Movie Management](#watchlist--movie-management)
6. [Invitation System](#invitation-system)
7. [Review System](#review-system)
8. [User Profile & Ratings](#user-profile--ratings)
9. [Database Schema](#database-schema)
10. [API Documentation](#api-documentation)
11. [Frontend Specifications](#frontend-specifications)
12. [Error Handling & Validation](#error-handling--validation)
13. [Security Requirements](#security-requirements)
14. [Performance & Scalability](#performance--scalability)
15. [Deployment & Infrastructure](#deployment--infrastructure)
16. [Not Doing (Out of Scope)](#not-doing-out-of-scope)

---

## Core Entities

The application manages four core entities with strict multi-group isolation:

### Groups
- Isolated movie groups (e.g. Friends, Family) hosted on one server
- Each group has its own watchlist, member list, invites, Feature Film picker rounds/history, and optional uploaded header logo (with `none` / `light` / `dark` backing tile)
- Deleting a group clears all group-scoped data while leaving user accounts and other groups intact

### Users
- Registration with email/password authentication via single-use invite token
- Account profile management (display name, email with current-password check, avatar color, password)
- Multi-group membership (`group_members`) with per-group `is_admin` (Group Admin) and server-wide `is_admin` (Server Admin)
- Group-scoped activity, rating history, and per-user notification preferences

### Movies (Watchlist)
- Group-scoped watchlist with metadata from the **TMDB v3 API**, plus manual-entry fallback (**Suggest a Film**) when no TMDB API key is configured in **Settings → Server Admin → Integrations**
- Genres, runtime, release year, synopsis, poster/backdrop URLs, and **Suggested By** attribution
- Short user reviews (max 140 chars) and blind ratings (1–10 IMDb-style)
- Independent per-user watch status tracking (submitting a rating defaults to marking the movie as watched, `mark_watched: true`, and watched state can still be toggled independently at any time)

### Reviews & Ratings
- Short user reviews on movies (max 140 characters, one per user per movie; admin delete supported)
- Rating system (**1–10 scale**, IMDb-style) with server-side blind-rating reveal

---

## User Management

### User Registration
- Invite-only email/password registration (`/register?token=...`)
- Pre-filled, editable display name and email address validated by single-use invite token
- Automatic redirect to standard `/login?invite=...` when an invite email matches an existing account

### User Authentication
- Secure login/logout with `bcrypt` password hashing and JWT bearer tokens
- Self-service forgot-password flow (when SMTP is configured) and Server Admin one-time 24h password reset links
- Configurable session duration (1, 7, 14, 30, or 90 days; default 30 days) and **Log Out All Sessions**

### User Profiles
- Editable display name, email, avatar color, and password in **Settings → Account → Profile & Security**
- Group-scoped member profile pages showing watched history, blind-locked/revealed ratings, reviews, and skips

---

## Authentication & Authorization

### Authentication Methods
- Password-based authentication with `bcrypt` hashing
- JWT token-based sessions (`PyJWT`, `Authorization: Bearer`)
- Session expiry enforcement and global revocation via `tokens_valid_after`
- Active group selection via `X-Group-Id` header (validated against group membership on every group-scoped request)

### Authorization Levels
- **Member:** Full watchlist, Feature Film picker, rating, review, skip, profile, and notification features within groups they belong to
- **Group Admin:** Scoped to their group(s) — manage group members (promote/demote Group Admin, remove from group), create/resend/revoke group invites, edit **Group Branding** (name + uploaded logo/backing), configure **Feature Film** settings & history, export/import the group's movie list, and edit/delete movies in that group. Cannot see users outside their own group
- **Server Admin:** Full server-wide control — create/delete groups, view and manage all server accounts (edit, promote/demote Server Admin, disable/enable, delete, generate password reset links, add existing users to groups), configure SMTP, TMDB/VAPID integrations, session settings, and run full JSON database backup & restore

---

## Admin & Group Administration

### First-Run Initialization
- First-run web setup screen (`/setup`, backed by `POST /api/auth/setup`)
- Automatically shown when zero users exist in the database
- Creates the initial active Server Admin account and first group, then signs in immediately
- Also offers one-time disaster-recovery backup restore (`POST /api/auth/setup/restore`)
- Permanently locks once any user exists (`403 Forbidden`)

### Server Admin Capabilities (**Settings → Server Admin**)
- **Groups:** List all groups with member/movie counts, create new groups via `+ New Group` modal, join/switch, and type-to-confirm group deletion
- **Server Users:** Searchable list of all accounts across groups (edit details, toggle Server Admin, generate reset links, disable/enable, permanently delete with `Deleted User` placeholders)
- **Email (SMTP):** Optional SMTP relay setup (plain, STARTTLS, SSL/TLS) + `Send Test Email`
- **Integrations:** Masked TMDB v3 API key and optional Web Push VAPID contact URI
- **Backup & Restore:** Full database JSON export/import (atomic transaction, 25 MB limit, includes `app_secrets` excluding `smtp_password`/`tmdb_api_key`)
- **Sessions:** Session duration limit and **Log Out All Sessions**

### Group Admin Capabilities (**Settings → Group** & **Members**)
- **Branding:** Group name and upload-only custom group logo (PNG/JPG/WebP up to 2 MB, server-resized to max 128×128 px via Pillow, SVG rejected) with optional **None / Light / Dark** backing tile and side-by-side Dark/Light preview
- **Feature Film:** Per-group max nominations per user (1–5) and clear group pick history
- **Export & Import:** Group-only movie list `.json` export and duplicate-skipping import
- **Members & Invites:** Group role management, member removal (account preserved), and invite creation/resend/revocation

---

## Watchlist & Movie Management

### Watchlist CRUD
- Fixed **Watchlist** page heading with **Suggest a Film** modal (TMDB search/import or manual entry)
- Paginated list with search by title, original title, genre, release year, or `Suggested By` member name, plus `All` / `Watched` / `Unwatched` filter pills and counts
- Edit movie metadata (Group Admin / Server Admin) and delete movies (suggester or admin, with confirmation)

### Rating System
- User ratings (**1–10 scale**, IMDb-style)
- Blind-rating logic enforced server-side: other members' ratings and the average stay hidden until the requesting user submits their own rating

---

## Invitation System

Group-scoped, single-use invitation links with optional SMTP email delivery:

- **Invite Creation:** Group Admins enter Display Name and optional Email to generate a single-use token link (`/register?token=...`) with expiry
- **Email Delivery Tracking & Resend:** Persists `email_sent_at` on `invites`, displays `Emailed` (with timestamp tooltip) or `Not emailed` in the invite Status column, and provides a **Resend** / **Send Email** action when SMTP is configured
- **Tailored New vs. Existing User Flows:**
  - **New user:** Receives a `"Create your account using this one-time link"` email and lands on the clean **Create Account** form (pre-filled, editable display name & email)
  - **Existing user:** Receives an `"Open Movie Night using this one-time link (or check Notifications in the app) to accept"` email AND an automatic in-app + Web Push `group_invite` notification. Signed-out existing users opening the invite link are redirected automatically to the standard `/login?invite=...` screen (joining on sign-in); already signed-in users get a 1-click **Join `<Group>`** screen
- **Privacy:** `POST /api/invites` does not expose to Group Admins whether an invited email already exists on the server; accepting or revoking an invite automatically cleans up pending `group_invite` notifications

---

## Review System

- Short user reviews (max 140 characters, one per user per movie)
- Edit own review; delete own review (or admin delete)

---

## User Profile & Ratings

- Group-scoped activity view per member: watched list, ratings (blind-locked if viewer hasn't rated), reviews, and skip log

---

## Database Schema

Managed via Alembic migrations (`001_initial_schema` through `011_invite_email_sent_at`):

### Core Tables
- `groups` (`id, name, movie_list_heading, logo_url [TEXT], logo_bg [none|light|dark], picker_max_nominations, created_by_user_id, created_at, updated_at`)
- `group_members` (`id, group_id, user_id, is_admin, joined_at`) — unique `(group_id, user_id)`
- `users` (`id, email, display_name, password_hash, avatar_color, is_active, is_admin, email_verified_at, last_seen_at, created_at, updated_at`)
- `user_settings` (`id, user_id, notification_new_movies, notification_new_ratings, notification_new_reviews, updated_at`)
- `invites` (`id, group_id, token, display_name, email, invited_by_user_id, expires_at, used_at, used_by_user_id, email_sent_at, created_at`)
- `password_reset_tokens` (`id, token, user_id, expires_at, used_at, created_at`)
- `movies` (`id, group_id, title, original_title, release_year, release_date, overview, poster_url, backdrop_url, genres, runtime, tmdb_id, imdb_id, tmdb_rating, added_by_user_id, created_at, updated_at`) — unique `(group_id, tmdb_id)` and `(group_id, imdb_id)`

### Relationship, Activity & Runtime Tables
- `watch_statuses` (`id, user_id, movie_id, watched_at`) — unique `(user_id, movie_id)`
- `ratings` (`id, user_id, movie_id, rating_value [1–10], created_at, updated_at`) — unique `(user_id, movie_id)`
- `reviews` (`id, user_id, movie_id, review_text [<=140], created_at, updated_at`) — unique `(user_id, movie_id)`
- `skip_logs` (`id, user_id, movie_id, reason [<=140], skipped_at`) — unique `(user_id, movie_id)`
- `picker_rounds` (`id, group_id, status, created_by_user_id, max_nominations, participants_json, winner_movie_id, winner_nominated_by_user_id, winner_index, spin_started_at, spin_duration_ms, completed_at, created_at, updated_at`)
- `picker_nominations` (`id, round_id, user_id, movie_id, created_at`) — unique `(round_id, user_id, movie_id)`
- `notifications` (`id, user_id, group_id, actor_user_id, movie_id, type [new_movie|new_rating|new_review|group_invite], title [<=140], body [<=280], link, is_read, created_at`)
- `push_subscriptions` (`id, user_id, endpoint, p256dh, auth, user_agent, created_at`) — unique `endpoint`
- `app_secrets` (`key, value, created_at, updated_at`) — auto-generated `SECRET_KEY`, VAPID keys, and masked external credentials (`smtp_password`, `tmdb_api_key`)
- `app_settings` (`key, value, updated_at`) — non-secret runtime server settings

---

## API Documentation

### Authentication & Invite Endpoints
- `GET /api/auth/bootstrap-status`
- `POST /api/auth/setup` (one-time Server Admin & first group creation; locked once any user exists)
- `POST /api/auth/setup/restore` (one-time disaster-recovery JSON backup restore; locked once any user exists)
- `POST /api/auth/login` (supports optional `invite_token` to auto-join a group on login)
- `POST /api/auth/register` (requires valid single-use invite token; allows custom email)
- `POST /api/auth/forgot-password` (when SMTP is configured; generic response prevents email enumeration)
- `GET /api/auth/reset-password/validate/{token}`, `POST /api/auth/reset-password`
- `GET /api/auth/me`, `POST /api/auth/heartbeat`, `POST /api/auth/logout`
- `GET /api/invites/validate/{token}` (returns `valid`, `group_name`, `display_name`, `email`, `expires_at`, `account_exists`)
- `POST /api/invites/accept` (authenticated 1-click group invite acceptance)
- `GET / POST /api/invites` (Group Admin / Server Admin)
- `POST /api/invites/{id}/resend` (Group Admin / Server Admin; resends invite email and updates `email_sent_at`)
- `DELETE /api/invites/{id}` (Group Admin / Server Admin; also cleans up pending `group_invite` notification)

### Group Endpoints
- `GET /api/groups` (caller's groups), `GET /api/groups/all` (Server Admin only)
- `POST /api/groups` (Server Admin only), `GET /api/groups/{id}`
- `PUT /api/groups/{id}` (Group Admin / Server Admin; name, `logo_bg`, `picker_max_nominations`)
- `POST /api/groups/{id}/logo`, `DELETE /api/groups/{id}/logo` (Group Admin / Server Admin; PNG/JPG/WebP ≤ 2 MB, server-resized to 128×128)
- `DELETE /api/groups/{id}` (Server Admin only; deletes group and group-scoped data, preserving user accounts)
- `POST /api/groups/{id}/members` (Server Admin only; add existing user directly)
- `PUT /api/groups/{id}/members/{user_id}/role`, `DELETE /api/groups/{id}/members/{user_id}` (Group Admin / Server Admin)

### Watchlist, Picker, Profile & Notification Endpoints
- `GET /api/health`, `GET /api/config` (`email_enabled` and public config)
- `GET /api/movies`, `POST /api/movies`, `GET / PUT / DELETE /api/movies/{id}`
- `GET /api/movies/tmdb/search`, `POST /api/movies/tmdb/import`
- `POST /api/movies/{id}/watch`
- `GET / PUT / DELETE /api/movies/{id}/ratings` (1–10 blind-rating enforcement; `PUT` defaults to `mark_watched: true`)
- `GET / POST /api/movies/{id}/reviews`, `PUT / DELETE /api/reviews/{id}`
- `GET / POST / DELETE /api/movies/{id}/skips`
- `GET /api/picker/state`, `POST /api/picker/rounds`, `POST /api/picker/rounds/{id}/join|ready|nominate|spin`, `POST /api/picker/solo-spin`, `GET / PUT /api/picker/settings`, `DELETE /api/picker/history`, `WS /api/picker/ws`
- `GET /api/members`, `GET /api/members/{id}` (group-scoped; emails hidden from non-Server-Admins)
- `GET /api/admin/users`, `PUT /api/admin/users/{id}`, `PUT /api/admin/users/{id}/status`, `PUT /api/admin/users/{id}/role`, `DELETE /api/admin/users/{id}`, `POST /api/admin/users/{id}/reset-password` (Server Admin only)
- `PUT /api/profile`, `PUT /api/profile/password`, `GET / PUT /api/profile/settings`
- `GET /api/notifications`, `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all`, `DELETE /api/notifications`
- `GET /api/notifications/push/vapid-public-key`, `GET /api/notifications/push/status`, `POST / DELETE /api/notifications/push/subscribe`, `POST /api/notifications/push/test`
- `GET /api/admin/backup/export`, `POST /api/admin/backup/import` (Server Admin only; full JSON backup/restore, 25 MB limit)
- `GET /api/admin/backup/movies/export`, `POST /api/admin/backup/movies/import` (Group Admin / Server Admin; active group movie list JSON transfer)
- `GET / PUT /api/admin/settings`, `POST /api/admin/sessions/logout-all`, `GET /api/admin/email/status`, `POST /api/admin/email/test` (Server Admin only)

> Interactive OpenAPI docs (`/api/docs`, `/api/redoc`, `/api/openapi.json`) are enabled only when `DEBUG=true`.

---

## Frontend Specifications

Vue 3 + TypeScript + Pinia + Tailwind CSS frontend with PWA and Android WebView support:

### Branding & Layout
- **Fixed App Branding:** Top-left sidebar, mobile top bar, and auth views (`/login`, `/register`, `/setup`, `/reset-password`) always display the Clapperboard icon and **Movie Night**
- **Per-Group Header Eyebrow:** Active group's optional uploaded logo (with `none` / `light` / `dark` backing tile) and group name appear cleanly above page titles, with a compact mobile group switcher for multi-group users
- **Navigation Sidebar:** `Movies` (opens **Watchlist**), `Feature Film`, `Members`, `Notifications` (unread badge), `Settings`, group switcher (when in multiple groups), and `Users Online`

### Responsive Settings UI (`SettingsView.vue` & `components/settings/*`)
- **Desktop (`md`+):** Top scope pills (**Account** | **Group** | **Server Admin**) controlling a compact sticky left sub-navigation and master–detail content pane (remembers last-visited section per scope; URL-synced via `?section=...`)
- **Mobile (`< md`):** Native drill-down menu grouped by scope with sticky `← Settings` back navigation and browser/Android Back button support
- **Sections:**
  - **Account:** Appearance (Dark/Light/System, 9 preset accents + custom hex picker, movies per page), Profile & Security (Profile + Change Password), Notifications (event toggles + Web Push / Android App Settings link)
  - **Group:** Branding (Group Name + upload-only Group Logo + None/Light/Dark backing + side-by-side Dark/Light preview), Feature Film, Export & Import (`Export Movies (.json)` / `Import Movies (.json)`)
  - **Server Admin:** Groups (`+ New Group` modal + mobile cards / desktop table), Server Users (filterable mobile cards / desktop table), Email (SMTP), Integrations, Backup & Restore, Sessions

### State Management
- Pinia stores: `auth`, `config`, `groups`, `movies`, `members`, `notifications`, `theme`, `toast`

---

## Error Handling & Validation

- Email format validation, password length validation (min 8 chars), review/skip character limits (140 chars), required field checks
- Server-side logo upload validation via Pillow (PNG/JPG/WebP only, 2 MB byte cap, 25 MP pixel cap, EXIF stripping, SVG blocked)
- Standardized FastAPI HTTP status codes and descriptive error responses

---

## Security Requirements

### Data Protection
- Password hashing with `bcrypt`
- Auto-generated persistent `SECRET_KEY` and VAPID key pair stored in PostgreSQL (`app_secrets`) when env overrides are unset; env vars always take precedence
- Parameterized queries via SQLModel/SQLAlchemy
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`)
- In-memory rate limiting (20 requests / 60s window per IP, bounded to 4,096 tracked IP buckets) on `/api/auth/login`, `/api/auth/register`, `/api/auth/setup`, `/api/auth/reset-password*`, `/api/auth/forgot-password`, and `/api/invites/validate/*` (trusts `X-Forwarded-For` only from private/loopback/link-local reverse proxy peers)
- CSRF mitigation via bearer JWT in the `Authorization` header
- Image upload XSS/DoS protection: raster-only allowlist (no SVG), streaming byte cap (2 MB), decompression bomb pixel cap, and full re-encoding via Pillow

### Access Control
- JWT token authentication via `PyJWT` (`Authorization: Bearer`)
- Strict multi-tenant isolation enforced via `GroupContext` (`X-Group-Id` verified against `group_members`)
- Role-based access control: Member vs. Group Admin vs. Server Admin (Group Admins cannot enumerate users outside their group)
- Token expiration enforcement (default 30 days) and force-logout revocation via `tokens_valid_after`

---

## Performance & Scalability

- Indexed foreign keys and composite `(group_id, tmdb_id)` / `(group_id, imdb_id)` constraints
- Compact WebP/PNG group logos (max 128×128 px, a few KB each) stored in Postgres
- Lazy-loaded admin settings and user lists in Settings UI

---

## Deployment & Infrastructure

### Services
- PostgreSQL 16 database (`movienight_db`, named Docker volume `movienight_db_data`)
- Consolidated `movienight` container (`node:20-alpine` frontend build → `python:3.12-slim` running as non-root `appuser` with FastAPI/uvicorn serving both `/api/*` and the compiled Vue 3 SPA on container port `8000`, mapped to host `${PORT:-3001}:8000`)
- Automatic Alembic migrations (`alembic upgrade head`) run in `backend/start.sh` on container startup
- Published via GitHub Actions to `ghcr.io/banditsoft/movienight:latest` (`main` / `v*`) and `:beta` (`beta`)

### Environment Variables
- **Required for production:** `POSTGRES_PASSWORD`, `APP_BASE_URL`
- **Auto-generated in DB:** `SECRET_KEY` and VAPID keys (`app_secrets`)
- **Optional:** `PORT` (default `3001`)
- **Managed in-app under Settings → Server Admin:** Optional SMTP relay, TMDB API key, Web Push contact email (`vapid_subject`), session duration, and **Log Out All Sessions**

---

## Not Doing (Out of Scope)

The following items have been intentionally removed from the project requirements:

- Editable user bio and interests
- Public/private profile toggles
- Favorite movies list & favorite genres
- Average ratings by genre & rating trends over time
- Rating distribution charts & top-rated movies lists
- Following / friends connections
- Custom per-group watchlist page headings (locked to **Watchlist**) and customizable app name/logo (locked to **Movie Night**)
- Admin Dashboard & Analytics (user stats, event counts/participation, growth & engagement metrics, system health indicators)
- Club Events & Movie Nights (event creation/scheduling, RSVP management, expiration handling, calendar integration)
- Comment & discussion threading
- Review moderation workflows (approval queue, content flagging, spam detection; basic admin delete remains supported)
