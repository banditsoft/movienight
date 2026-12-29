# Project State - Film Club App

### Agent Rules
- Never run `git commit`, `git push`, or other git write commands. Leave all changes uncommitted so I can review and commit them myself.
- Do not modify `REQUIREMENTS.md` (it is frozen as the specification).

### UI Design Reference

**Primary design concept:** `docs/design/concept.png`

Use this image as the primary visual reference when implementing
or modifying the frontend.

Design direction:
- Dark navy/charcoal colour scheme.
- Blue primary action buttons.
- Green watched status indicators.
- Rounded cards with subtle borders.
- Movie posters alongside movie titles.
- Member avatars showing who has watched each movie.
- Clean, responsive dashboard layout.

Functional design principles:
- Members share a common movie list.
- Members can independently mark movies as watched.
- Display which members have watched each movie.
- One member's watched status must not affect another member.
- Movies remain visible regardless of watched status.

Treat the image as a visual guide, not a pixel-perfect specification.

## Status: Manual E2E Testing (Stages 1–4) - PAUSED

### Implementation Summary
- **Stage 1**: Docker Compose setup, database models (User, Movie, Rating, Review), git repository initialized ✓
- **Stage 2**: Authentication endpoints (register, login, refresh) implemented ✓
- **Stage 3**: Movie management routes integrated with TMDB API ✓
- **Stage 4**: Review endpoints fully implemented:
  - GET `/api/reviews/{movie_id}` (line 558)
  - POST `/api/reviews` (line 577) with character limit and duplicate prevention
  - PUT `/api/reviews/{review_id}` (line 615) for updates
  - DELETE `/api/reviews/{review_id}` (line 642) with movie validation
- **Models**: User, UserSettings, Invite, Movie, Rating, Review, SkipLog, UserSkip in `backend/db/models.py` ✓

### Files Modified This Stage
- `backend/main.py`: Added review CRUD endpoints
- `backend/db/models.py`: Added Review model

### Manual Testing Phase (Stages 1–4)

**Current Focus:** End-to-end manual testing before proceeding to Stage 5 (frontend integration).

#### Testing Checklist - Stages 1–4

**Stage 1: Docker Compose & Database Models**
- [ ] Stack starts cleanly with `docker compose up -d`
- [ ] All containers become healthy (check ports 80, 5432, 6379)
- [ ] Database models verified: users, user_settings, invites, movies, ratings, reviews, skip_logs, user_skips tables exist

**Stage 2: Authentication Endpoints**
- [ ] POST `/auth/register` - creates new user account
- [ ] POST `/auth/login` - returns valid JWT token
- [ ] Token refresh flow works when JWT expires
- [ ] Invalid credentials return proper error responses

**Stage 3: Movie Management & TMDB API Integration**
- [ ] GET `/api/movies` - lists movies successfully
- [ ] Search functionality works with movie query parameters
- [ ] Individual movie details endpoint returns expected data
- [ ] TMDB API calls are properly cached/validated

**Stage 4: Review System (Critical Focus)**
- [ ] POST `/api/reviews` - creates new review with valid input
- [ ] Character limit enforcement (~140 chars for content)
- [ ] Duplicate prevention: second POST with same movie_id + user_id fails gracefully
- [ ] GET `/api/reviews/{movie_id}` returns all reviews for a movie
- [ ] PUT `/api/reviews/{review_id}` updates existing review
- [ ] DELETE `/api/reviews/{review_id}` removes review (validates movie ownership)
- [ ] Watched status tracking works via User_Movies relationship
- [ ] Rating system (1-5 stars) integrates with reviews

#### Stack Start Commands
```bash
cd /home/owen/git/film-club-app
docker compose up -d --build
```

**Health Check:**
```bash
# Backend API (Port 8000) - Swagger docs verify backend is serving
curl http://localhost:8000/docs

# Frontend SPA (Port 3000) - Vue app served here
curl http://localhost:3000

# Database verification (PostgreSQL)
docker compose exec postgres psql -U user -d filmclub -c '\dt'

# Cache verification (Redis)
docker compose exec redis redis-cli ping

# Database (PostgreSQL, Port 5432)
docker compose exec postgres psql -U filmclub -c '\dt'

# Cache (Redis, Port 6379)
docker compose exec redis redis-cli ping
```

#### Bug Tracking Template
Report any issues in this format:
```
[Stage X] Component/Feature | Observed Behavior | Expected Behavior | Steps to Reproduce
```

#### Bug Fixes (2026-12-29)

All Docker build errors resolved:

**Frontend Build Issues:**
1. `npm ci` → `npm install`: Generated missing package-lock.json
2. Removed invalid `@types/vue` dependency (deprecated/removed package)
3. Removed server.proxy from vite.config.ts (undefined env var causing errors)
4. Fixed duplicate `build:` line in vite.config.ts
5. Reordered Dockerfile COPY commands: config files before npm install
6. Fixed index.html entry point: `/src/main.js` → `/src/main.ts`
7. Converted store methods to arrow functions (ES method decl doesn't work with Vue defineStore)

#### Next Steps After Testing
- Review collected bugs/issues
- Fix any critical blockers
- Resume Stage 5 implementation when ready
