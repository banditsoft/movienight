# Project State - Film Club App

### Agent Rules
- Never run `git commit`, `git push`, or other git write commands. Leave all changes uncommitted so I can review and commit them myself.
- Do not modify `REQUIREMENTS.md` (it is frozen as the specification).

## Status: Ready for Stage 5 Implementation - ACTIVE

### Implementation Summary
- **Stage 1**: Docker Compose setup, database models (User, Movie, Rating, Review), git repository initialized ✓
- **Stage 2**: Authentication endpoints (register, login, refresh) implemented ✓
- **Stage 3**: Movie management routes integrated with TMDB API ✓
- **Stage 4**: Review endpoints fully implemented:
  - GET `/api/reviews/{movie_id}` (line 558)
  - POST `/api/reviews` (line 577) with character limit and duplicate prevention
  - PUT `/api/reviews/{review_id}` (line 615) for updates
  - DELETE `/api/reviews/{review_id}` (line 642) with movie validation
- **Stage 5**: Movie night features pending implementation:
  - Random movie picker logic
  - Spinning wheel UI component
  - Selection rules (max N votes, re-watch prevention)
  - **Status**: Ready to implement

- **Models**: User, UserSettings, Invite, Movie, Rating, Review, SkipLog, UserSkip in `backend/db/models.py` ✓

### Current Focus: Stage 5 Implementation (Movie Night Features)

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

**Deployment Issues:**
- Resolved port 3000 conflict by removing conflicting open-webui container

#### Implementation Roadmap

**Completed**: Stages 1–4 ✓  
**Active**: Stage 5 - Movie Night Features  
**Pending**: Stages 6–7 (Frontend integration, Admin panel)

### Next Steps for Stage 5
- Implement random movie picker logic in backend API
- Create spinning wheel UI component in frontend
- Add selection rules validation (max N votes per event, re-watch prevention)
