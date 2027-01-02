# Movie Night
## Project Requirements and Technical Specification

**Document version:** 2.9
**Last updated:** 2 January 2027

---

**Project type:** Self-hosted private movie club application  
**Platforms:** Web and mobile (Progressive Web App)  
**Development approach:** Incremental development

---

# Table of Contents

1. [Core Entities](#core-entities)
2. [User Management](#user-management)
3. [Authentication & Authorization](#authentication--authorization)
4. [Admin Panel](#admin-panel)
5. [Movie Management](#movie-management)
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

The application manages three core entities with comprehensive CRUD operations:

### Users
- Registration with email/password authentication
- Profile management (display name, avatar color)
- Rating history and movie preferences
- Notifications

### Movies
- Movie database with metadata from external APIs (**TMDB v3 API**), with manual-entry fallback when no TMDB API key is configured in **Settings → Admin**
- Tags/categories (genres) and ratings
- User reviews (max 140 chars) and blind ratings (1–10 IMDb-style)
- Independent per-user watch status tracking (submitting a rating defaults to marking the movie as watched, `mark_watched: true`, and watched state can still be toggled independently at any time)

### Comments/Reviews
- Short user reviews on movies (max 140 characters, one per user per movie; admin delete supported)
- Rating system (**1–10 scale**, IMDb-style) with server-side blind-rating reveal

---

## User Management

The system includes comprehensive user management capabilities:

### User Registration
- Email/password authentication
- Name and display name fields
- Profile picture upload support

### User Authentication
- Secure login/logout functionality
- Session management
- Password reset capability
- OAuth integration (future enhancement)

### User Profiles
- Editable profile information
- Avatar/image management
- Rating history display

---

## Authentication & Authorization

The application implements secure authentication and authorization:

### Authentication Methods
- Password-based authentication with hashing
- JWT token-based sessions
- Session timeout handling
- Refresh token rotation (future enhancement)

### Authorization Levels
- Guest access (limited viewing)
- User access (full features)
- Admin access (management tools)

---

## Admin Panel

The admin panel provides system-wide management:

### Admin Initialization
- First-run web setup screen (`/setup`, backed by `POST /api/auth/setup`)
- Automatically shown when zero users exist in the database
- Creates the initial active admin account (email, display name, password) and signs in immediately
- Permanently locks once any user exists (`403 Forbidden`)

### Admin Features
- User management (create, ban, reset passwords)
- Database backup & restore (admin-only JSON export/import in Settings, including `app_secrets` with a security warning; one-time disaster-recovery restore on `/setup`)

---

## Movie Management

Comprehensive movie management capabilities:

### Movie CRUD
- Create movies with metadata (title, year, director, genre)
- Read and search existing movies
- Update movie information
- Delete movies (with confirmation; only the member who added the movie or an admin can delete it)

### Movie Metadata
- Title, release year, runtime
- Director, cast information
- Genre classifications and tags
- Poster images from external sources
- Plot summaries and descriptions

### Rating System
- User ratings (**1–10 scale**, IMDb-style)
- Blind-rating logic enforced server-side: other members' ratings and the average stay hidden until the requesting user submits their own rating
- Average rating calculation (revealed after rating)

---

## Invitation System

Email invitations and guest management:

### Invite Creation
- Email-based invite generation
- One-time use tokens
- Expiration dates on invites
- Custom messages per invitation

### Guest Management
- Convert invite to user account
- Manage invite list
- Send bulk invitations
- Track invitation status

---

## Review System

User reviews and ratings:

### Review Creation
- Title, content, rating for each review
- Associated movie
- Timestamp of review
- Edit/delete functionality
- Rating system enforcement

---

## User Profile & Ratings

Profile customization and rating display:

### Profile Features
- Display name override option
- Activity feed

### Rating Display
- Personal rating history
- Watched vs. to-watch lists

---

## Database Schema

Database models for all entities:

### Core Tables
- `users` (id, email, display_name, password_hash, avatar_color, is_active, is_admin, last_seen_at, created_at, updated_at)
- `user_settings` (id, user_id, notification_new_movies, notification_new_ratings, notification_new_reviews, updated_at)
- `invites` (id, token, email, invited_by_user_id, expires_at, used_at, used_by_user_id, created_at)
- `password_reset_tokens` (id, token, user_id, expires_at, used_at, created_at)
- `movies` (id, title, original_title, release_year, release_date, overview, poster_url, backdrop_url, genres, runtime, tmdb_id, imdb_id, tmdb_rating, added_by_user_id, created_at, updated_at)

### Relationship & Activity Tables
- `watch_statuses` (id, user_id, movie_id, watched_at) — unique `(user_id, movie_id)`
- `ratings` (id, user_id, movie_id, rating_value [1–10], created_at, updated_at) — unique `(user_id, movie_id)`
- `reviews` (id, user_id, movie_id, review_text [<=140], created_at, updated_at) — unique `(user_id, movie_id)`
- `skip_logs` (id, user_id, movie_id, reason [<=140], skipped_at) — unique `(user_id, movie_id)`
- `notifications` (id, user_id, actor_user_id, movie_id, type [`new_movie` | `new_rating` | `new_review`], title [<=140], body [<=280], link, is_read, created_at)
- `push_subscriptions` (id, user_id, endpoint, p256dh, auth, user_agent, created_at) — unique `endpoint`
- `app_secrets` (key, value, created_at, updated_at) — stores auto-generated `SECRET_KEY` and VAPID key pair when env overrides are unset

---

## API Documentation

Backend RESTful API specifications:

### Authentication & Invite Endpoints
- `GET /api/auth/bootstrap-status`
- `POST /api/auth/setup` (one-time admin creation; locked once any user exists)
- `POST /api/auth/setup/restore` (one-time disaster-recovery JSON backup restore; locked once any user exists)
- `POST /api/auth/login`
- `POST /api/auth/register` (requires valid single-use invite token)
- `GET /api/auth/me`
- `POST /api/auth/heartbeat` (updates online presence)
- `POST /api/auth/logout`
- `GET /api/invites/validate/{token}`
- `GET / POST /api/invites` (admin only)
- `DELETE /api/invites/{id}` (admin only)
- `GET /api/auth/reset-password/validate/{token}`
- `POST /api/auth/reset-password` (sets new password via single-use 24h token and signs user in)

### Movie & Activity Endpoints
- `GET /api/health`, `GET /api/config` (public branding: `sidebar_heading`, `movie_list_heading`, `sidebar_logo_url`)
- `GET /api/movies` (paginated, search by title/original title/genre/release year/`added_by` member name, `status=all|watched|unwatched`, counts, `added_by`, `watched_by`)
- `POST /api/movies` (manual entry), `GET / PUT / DELETE /api/movies/{id}` (`PUT` admin only; `DELETE` allowed for the member who added the movie or an admin)
- `GET /api/movies/tmdb/search`, `POST /api/movies/tmdb/import`
- `POST /api/movies/{id}/watch` (independent per-user watched toggle)
- `GET / PUT / DELETE /api/movies/{id}/ratings` (1–10 blind-rating enforcement; `PUT` defaults to `mark_watched: true`)
- `GET / POST /api/movies/{id}/reviews`, `PUT / DELETE /api/reviews/{id}` (max 140 chars)
- `GET / POST / DELETE /api/movies/{id}/skips`
- `GET /api/members`, `GET /api/members/{id}` (blind-locks unrated movie scores; admins also see disabled members)
- `DELETE /api/members/{id}` (admin only; permanently deletes member, removes their activity/personal rows, nullifies owner FKs so retained records display `Deleted User`, and prunes them from `picker_rounds.participants_json`; self-delete blocked)
- `PUT /api/members/{id}/status` (admin only; enable/disable account, self-disable blocked)
- `PUT /api/members/{id}/role` (admin only; promote/demote admin role, self-demote blocked)
- `POST /api/members/{id}/reset-password` (admin only; generates single-use 24h reset link and invalidates prior unused links)
- `PUT /api/profile`, `PUT /api/profile/password`, `GET / PUT /api/profile/settings`
- `GET /api/notifications` (`unread_only`, `limit`; returns items and `unread_count`)
- `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all`, `DELETE /api/notifications`
- `GET /api/notifications/push/vapid-public-key`, `GET /api/notifications/push/status`
- `POST /api/notifications/push/subscribe`, `DELETE /api/notifications/push/subscribe`, `POST /api/notifications/push/test`
- `GET /api/admin/backup/export` (admin only; downloads versioned JSON backup of all tables including `app_secrets`)
- `POST /api/admin/backup/import` (admin only; validates and atomically restores JSON backup, 25 MB limit)
- `GET /api/admin/settings`, `PUT /api/admin/settings` (admin only; branding, SMTP, TMDB key, VAPID contact email, session duration with masked secrets)
- `POST /api/admin/sessions/logout-all` (admin only; revokes all existing JWTs via `tokens_valid_after`)
- `GET /api/admin/email/status`, `POST /api/admin/email/test` (admin only; checks optional SMTP relay status and sends a test email)

> Interactive OpenAPI docs (`/api/docs`, `/api/redoc`, `/api/openapi.json`) are enabled only when `DEBUG=true`.

### Future Enhancement Endpoints
- Password reset flow (`/auth/forgot-password`, `/auth/reset-password`)

---

## Frontend Specifications

Vue 3 frontend with PWA capabilities:

### UI Components
- Navigation sidebar (`Movies`, `Members`, `Notifications` with unread badge, `Settings`, `Users Online`)
- Movie table and detail views with add-movie modal
- User profile and activity view
- Member directory and admin invite manager
- Notifications view (in-app feed, unread indicators, mark-all-read, clear-all) backed by service worker (`/sw.js`) for Web Push on mobile/PWA
- Settings view (**Account** tab: appearance, profile, password, notification preferences, per-device Web Push enable/disable/test; **Admin** tab: branding, SMTP, integrations, session duration + **Log Out All Sessions**, picker settings, JSON backup & restore with security warning)

### Responsive Design
- Mobile-first approach
- Tablet optimization
- Desktop full features
- Accessibility compliance (WCAG)

### State Management & Theming
- Pinia stores for auth, config, movies, members, notifications, theme, and toasts
- API service layer
- Client-side appearance settings in **Settings**: Dark / Light / System mode + 8 accent color themes (persisted in `localStorage`)
- Runtime-configurable branding (`sidebar_heading`, `movie_list_heading`, `sidebar_logo_url`) managed in **Settings → Admin** and loaded from `GET /api/config`
- Local storage sync for offline support (future PWA enhancement)

---

## Error Handling & Validation

Comprehensive error handling and validation:

### Input Validation
- Email format validation
- Password strength requirements
- Character limits on text fields (140 chars)
- Required field checking

### Error Responses
- Standardized error format
- HTTP status codes
- Descriptive error messages
- Rate limiting headers

---

## Security Requirements

Application security measures:

### Data Protection
- Password hashing with `bcrypt`
- Auto-generated persistent `SECRET_KEY` and VAPID key pair stored in PostgreSQL (`app_secrets`) when env overrides are unset; env vars always take precedence
- SQL injection prevention (parameterized queries via SQLModel/SQLAlchemy)
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`)
- In-memory rate limiting (20 requests / 60s window per IP, bounded to 4,096 tracked IP buckets with automatic eviction of stale entries) on `/api/auth/login`, `/api/auth/register`, `/api/auth/setup`, `/api/auth/reset-password*`, `/api/auth/forgot-password`, and `/api/invites/validate/*` (trusts `X-Forwarded-For` only when the direct peer is a private/loopback/link-local reverse proxy)
- CSRF mitigation via bearer JWT in the `Authorization` header rather than ambient cookies

### Access Control
- JWT token authentication via `PyJWT` (`Authorization: Bearer`, stored client-side in `localStorage`)
- Role-based access control (member vs. admin)
- Token expiration enforcement (default 30 days, configurable in **Settings → Admin → Sessions**) and force-logout revocation via `tokens_valid_after`
- HttpOnly/Secure cookie-based auth (future hardening option)

---

## Performance & Scalability

Performance optimization guidelines:

### Optimization Targets
- < 200ms page load times
- < 100ms API response times
- Database query indexing
- Caching strategies (Redis/CDN)

### Scalability Considerations
- Horizontal scaling ready
- Load balancer compatible
- Stateless backend design
- Horizontal database sharding potential

---

## Deployment & Infrastructure

Docker Compose deployment configuration:

### Services
- PostgreSQL 16 database (`movienight_db`, named Docker volume `movienight_db_data`)
- Consolidated `movienight` container using the prebuilt image from GitHub Container Registry (built from the root multi-stage `Dockerfile`: `node:20-alpine` frontend build → `python:3.12-slim` running as non-root `appuser` with FastAPI/uvicorn serving both `/api/*` and the compiled Vue 3 SPA on container port `8000`, mapped to host `${PORT:-3001}:8000`; published via GitHub Actions on pushes to `main` and `v*` tags)
- Automatic Alembic migrations (`alembic upgrade head`) run in `backend/start.sh` on container startup
- Redis cache (optional, not currently included)

### Environment Variables
See `.env.example` for full documentation (infrastructure/bootstrap settings only):
- **Required for production:** `POSTGRES_PASSWORD`, `APP_BASE_URL`
- **Auto-generated in DB (no `.env` entry needed):** `SECRET_KEY` and VAPID keys (persisted in `app_secrets` and included in JSON backups)
- **Optional:** `PORT` (default `3001`)
- **Managed in-app under Settings → Admin (stored in PostgreSQL):** Branding (`sidebar_heading`, `movie_list_heading`, `sidebar_logo_url`), optional SMTP relay, TMDB API key, Web Push contact email (`vapid_subject`), session duration (default 30 days), and **Log Out All Sessions**. External credentials (`smtp_password`, `tmdb_api_key`) are masked in the UI/API and excluded from JSON backup exports.

---

## Development Approach and Project Management

Development should be incremental. Do not attempt to implement the entire application in one large operation. Work through logical development milestones, ensuring each stage works before moving to the next.

**Suggested development stages:**

### Stage 1 – Foundation
- Project structure
- FastAPI backend
- Vue frontend
- PostgreSQL database
- Docker Compose development environment
- Basic application startup

### Stage 2 – Authentication
- Member registration through invitations
- Login and logout
- Administrator account
- Member management
- Permissions

### Stage 3 – Movie Management
- TMDB integration
- Movie search
- Add movies
- Movie lists
- Movie details and artwork

### Stage 4 – Member Activity
- Watched status
- Individual ratings
- Reviews
- Skipped status
- Shared activity display
- Blind-rating logic

### Stage 5 – Movie Night (Basic UI for Testing)
- Backend: Main app functionality (movie lists, browsing, ratings, reviews)
- **Frontend: Basic wireframe UI to test main application features**
  - Home page with movie list display
  - Movie detail pages
  - User profile and activity views
  - Rating/review input forms
  - Navigation and layout structure
- Defer optional extras like spinning wheel visual component

### Stage 6 – Notifications
- In-app notifications
- Individual notification preferences
- Additional delivery methods where appropriate

### Stage 7 – Finalisation
- PWA support
- Responsive design refinement
- Security review
- Automated testing
- Production Docker configuration
- Backup and restore documentation
- Deployment to the homelab

The development order may be adjusted where there is a good technical reason.

---

## Not Doing (Out of Scope)

The following items have been intentionally removed from the project requirements:

- Editable user bio and interests
- Public/private profile toggles
- Favorite movies list & favorite genres
- Average ratings by genre & rating trends over time
- Rating distribution charts & top-rated movies lists
- Following / friends connections
- Custom group-specific movie titles
- Admin Dashboard & Analytics (user stats, event counts/participation, growth & engagement metrics, system health indicators)
- Club Events & Movie Nights (event creation/scheduling, RSVP management, expiration handling, calendar integration)
- Groups (multi-group CRUD, group member management/permissions, group-scoped movie lists, announcements)
- Comment & discussion threading
- Review moderation workflows (approval queue, content flagging, spam detection; basic admin delete remains supported)

---
