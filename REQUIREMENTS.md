# Movie Night
## Project Requirements and Technical Specification

**Document version:** 2.5
**Last updated:** 30 December 2026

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
6. [Club Events & Movie Nights](#club-events--movie-nights)
7. [Invitation System](#invitation-system)
8. [Group Management](#group-management)
9. [Review System](#review-system)
10. [User Profile & Ratings](#user-profile--ratings)
11. [Admin Dashboard & Analytics](#admin-dashboard--analytics)
12. [Database Schema](#database-schema)
13. [API Documentation](#api-documentation)
14. [Frontend Specifications](#frontend-specifications)
15. [Error Handling & Validation](#error-handling--validation)
16. [Security Requirements](#security-requirements)
17. [Performance & Scalability](#performance--scalability)
18. [Deployment & Infrastructure](#deployment--infrastructure)

---

## Core Entities

The application manages five core entities with comprehensive CRUD operations:

### Users
- Registration with email/password authentication
- Profile management (name, bio, avatar, display name preference)
- Rating history and movie preferences
- Membership in groups and club events
- Social features (following, notifications)

### Movies
- Movie database with metadata from external APIs (**TMDB v3 API**), with manual-entry fallback when `TMDB_API_KEY` is not configured
- Custom titles for group-specific naming (future enhancement)
- Tags/categories (genres) and ratings
- User reviews (max 140 chars) and blind ratings (1–10 IMDb-style)
- Independent per-user watch status tracking (decoupled from ratings)

### Groups
- Private or public club groups
- Group settings and permissions
- Group member management
- Group events and discussions

### Events
- Movie night scheduling
- RSVP functionality with expiration handling
- Event details and descriptions
- Integration with calendar systems

### Comments/Reviews
- Short user reviews on movies (max 140 characters, one per user per movie)
- Rating system (**1–10 scale**, IMDb-style) with server-side blind-rating reveal
- Comment threading for discussions (deferred / future enhancement)
- Review moderation by admins (admin delete supported; broader workflow deferred)

---

## User Management

The system includes comprehensive user management capabilities:

### User Registration
- Email/password authentication
- Name and display name fields
- Bio and profile information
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
- Favorite movies list
- Public/private profile toggles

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
- Group member permissions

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
- Event approval/rejection
- Review moderation
- System health monitoring
- Analytics dashboard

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
- Rating distribution charts (future enhancement)
- Top-rated movies lists (future enhancement)

---

## Club Events & Movie Nights

Event management for movie nights:

### Event Creation
- Title, date, time, location
- Description and movie selection
- RSVP limits and requirements
- Event status (planned, confirmed, completed)

### RSVP Management
- Join/leave event functionality
- Confirmation tracking
- Expiration handling for unconfirmed RSVPs
- Email notification placeholders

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

## Group Management

Club group and community features:

### Group CRUD
- Create, read, update, delete groups
- Public/private settings
- Member management
- Group description and settings

### Group Features
- Discussion threads
- Shared movie lists
- Event creation within groups
- Group announcements

---

## Review System

User reviews and ratings:

### Review Creation
- Title, content, rating for each review
- Associated movie or event
- Timestamp of review
- Edit/delete functionality

### Review Moderation
- Admin review approval workflow
- Flagging inappropriate content
- Spam detection integration
- Rating system enforcement

---

## User Profile & Ratings

Profile customization and rating display:

### Profile Features
- Display name override option
- Bio and interests
- Favorite genres
- Social connections (friends/following)
- Activity feed

### Rating Display
- Personal rating history
- Average ratings by genre
- Watched vs. to-watch lists
- Rating trends over time

---

## Admin Dashboard & Analytics

System-wide monitoring and analytics:

### Dashboard Features
- User statistics (total users, active users)
- Event counts and participation rates
- Movie library size
- System health indicators

### Analytics
- User growth tracking
- Engagement metrics
- Popular movies/events
- Feature usage reports

---

## Database Schema

Database models for all entities:

### Core Tables (Implemented — Stages 1–5)
- `users` (id, email, display_name, password_hash, avatar_color, is_active, is_admin, last_seen_at, created_at, updated_at)
- `user_settings` (id, user_id, notification_new_movies, notification_new_ratings, notification_new_reviews, updated_at)
- `invites` (id, token, email, invited_by_user_id, expires_at, used_at, used_by_user_id, created_at)
- `movies` (id, title, original_title, release_year, release_date, overview, poster_url, backdrop_url, genres, runtime, tmdb_id, imdb_id, tmdb_rating, added_by_user_id, created_at, updated_at)

### Relationship & Activity Tables (Implemented — Stages 1–5)
- `watch_statuses` (id, user_id, movie_id, watched_at) — unique `(user_id, movie_id)`, decoupled from ratings
- `ratings` (id, user_id, movie_id, rating_value [1–10], created_at, updated_at) — unique `(user_id, movie_id)`
- `reviews` (id, user_id, movie_id, review_text [<=140], created_at, updated_at) — unique `(user_id, movie_id)`
- `skip_logs` (id, user_id, movie_id, reason [<=140], skipped_at) — unique `(user_id, movie_id)`

### Deferred Tables (Future Stages)
- Groups, Group_Members, Events, User_Events, Notifications

---

## API Documentation

Backend RESTful API specifications:

### Authentication & Invite Endpoints (Implemented)
- `GET /api/auth/bootstrap-status`
- `POST /api/auth/setup` (one-time admin creation; locked once any user exists)
- `POST /api/auth/login`
- `POST /api/auth/register` (requires valid single-use invite token)
- `GET /api/auth/me`
- `POST /api/auth/heartbeat` (updates online presence)
- `POST /api/auth/logout`
- `GET /api/invites/validate/{token}`
- `GET / POST /api/invites` (admin only)
- `DELETE /api/invites/{id}` (admin only)

### Movie & Activity Endpoints (Implemented)
- `GET /api/health`, `GET /api/config` (public branding: `sidebar_heading`, `movie_list_heading`, `sidebar_logo_url`)
- `GET /api/movies` (paginated, search by title/original title/genre/release year/`added_by` member name, `status=all|watched|unwatched`, counts, `added_by`, `watched_by`)
- `POST /api/movies` (manual entry), `GET / PUT / DELETE /api/movies/{id}` (only the member who added the movie or an admin can delete it)
- `GET /api/movies/tmdb/search`, `POST /api/movies/tmdb/import`
- `POST /api/movies/{id}/watch` (independent per-user watched toggle)
- `GET / PUT / DELETE /api/movies/{id}/ratings` (1–10 blind-rating enforcement)
- `GET / POST /api/movies/{id}/reviews`, `PUT / DELETE /api/reviews/{id}` (max 140 chars)
- `GET / POST / DELETE /api/movies/{id}/skips`
- `GET /api/members`, `GET /api/members/{id}` (blind-locks unrated movie scores)
- `PUT /api/profile`, `PUT /api/profile/password`, `GET / PUT /api/profile/settings`

> Interactive OpenAPI docs (`/api/docs`, `/api/redoc`, `/api/openapi.json`) are enabled only when `DEBUG=true`.

### Deferred Endpoints (Future Stages)
- Password reset flow (`/auth/forgot-password`, `/auth/reset-password`)
- Groups, Events/RSVP, and Admin Analytics dashboard endpoints

---

## Frontend Specifications

Vue 3 frontend with PWA capabilities:

### UI Components
- Navigation sidebar
- Movie cards and lists
- Event RSVP interface
- User profile editor
- Admin dashboard widgets

#### UI Implementation Phases

**Phase 1 – Wireframe (Stage 5 Focus)**
- Basic functional layouts prioritising core interactions over aesthetics
- Minimal styling or simple CSS framework
- Placeholder images where needed
- Focus on navigation flow and main user actions
- Testable functionality for early feedback loops

**Phase 2 – Integration (Stage 6)**
- Connect wireframes to backend APIs via Pinia stores
- Implement routing between pages
- Handle API data loading, caching, and error states

**Phase 3 – Polish (Stage 7)**
- Consistent typography and color palette
- Responsive breakpoints and touch targets
- Animations and micro-interactions
- Accessibility improvements (contrast, focus states, screen reader support)

> **Note:** Core app features must be testable in wireframe form by end of Stage 5. Optional extras (e.g., animated spinning wheel) deferred to later refinement.

### Responsive Design
- Mobile-first approach
- Tablet optimization
- Desktop full features
- Accessibility compliance (WCAG)

### State Management & Theming
- Pinia stores for auth, config, movies, members, user, theme, and toasts
- API service layer
- Client-side appearance settings in **Settings**: Dark / Light / System mode + 8 accent color themes (persisted in `localStorage`)
- Runtime-configurable branding (`SIDEBAR_HEADING`, `MOVIE_LIST_HEADING`, `SIDEBAR_LOGO_URL`) loaded from `GET /api/config`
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
- Password hashing with bcrypt/argon2 (implemented with `bcrypt`)
- Startup guard refusing weak or placeholder `SECRET_KEY` values when `DEBUG=false`
- SQL injection prevention (parameterized queries via SQLModel/SQLAlchemy)
- Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`)
- In-memory rate limiting (20 requests / 60s window per IP) on `/api/auth/login`, `/api/auth/register`, `/api/auth/setup`, and `/api/invites/validate/*`
- CSRF token validation (JWT bearer token in `Authorization` header rather than ambient cookies)

### Access Control
- JWT token authentication
- Role-based access control
- Session timeout enforcement
- Secure cookie flags (HttpOnly, Secure)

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
- Consolidated `movienight` container built from the root multi-stage `Dockerfile` (`node:20-alpine` frontend build → `python:3.12-slim` FastAPI/uvicorn serving both `/api/*` and the compiled Vue 3 SPA on container port `8000`, mapped to host `${PORT:-3001}:8000`; port `3000` is reserved on host)
- Automatic Alembic migrations (`alembic upgrade head`) run in `backend/start.sh` on container startup
- Redis cache (optional, not currently included)

### Environment Variables
See `.env.example` for full documentation:
- **Required for production:** `POSTGRES_PASSWORD`, `SECRET_KEY`, `APP_BASE_URL`, `CORS_ORIGINS`
- **Optional:** `TMDB_API_KEY`, `PORT` (default `3001`), `ACCESS_TOKEN_EXPIRE_MINUTES` (default `10080`)
- **Branding:** `SIDEBAR_HEADING`, `MOVIE_LIST_HEADING`, `SIDEBAR_LOGO_URL`
- **Database & Debug:** `POSTGRES_DB`, `POSTGRES_USER`, `DEBUG` (default `false`; gates `/api/docs` and weak `SECRET_KEY` check)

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
