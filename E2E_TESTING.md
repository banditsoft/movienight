# End-to-End Testing Checklist

## Manual Testing Phase (2026-12-29)

### 1. Service Health Checks ✅

#### Backend (Port 8000)
```bash
curl http://localhost:8000/docs
# Should return Swagger UI HTML
curl http://localhost:8000/health
# Should return {"status":"healthy"} or similar
```

#### Frontend (Port 3000) ✅
```bash
curl http://localhost:3000
# Should return Vue SPA HTML shell
```

#### Database (Port 5432)
```bash
docker compose exec postgres psql -U filmclub -d filmclub -c '\dt'
# Should list tables: movies, reviews, users (or similar)
```

---

### 2. API Endpoint Testing

#### Authentication Endpoints
```bash
# Register a new user
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@example.com","password":"secure123"}'

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"secure123"}'
```

#### Movies Endpoints
```bash
# Get all movies (requires auth)
curl http://localhost:8000/api/movies \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"

# Create a new movie
curl -X POST http://localhost:8000/api/movies \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -d '{"title":"Test Movie","year":2025,"rating":4.5}'
```

#### Reviews Endpoints
```bash
# Create a review
curl -X POST http://localhost:8000/api/movies/{id}/reviews \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -d '{"rating":5,"comment":"Great film!"}'
```

---

### 3. Frontend SPA Testing

#### In-Browser Manual Testing
1. Open browser to `http://localhost:3000`
2. Verify app loads without errors
3. Test navigation between routes
4. Test login/register forms
5. Create a new movie through UI
6. Add reviews to movies
7. Check that data persists in database

#### Console Checks
```bash
# Should have no console errors
# Watch for Vue warnings, API call failures
```

---

### 4. Container Logs (if issues occur)

```bash
# Backend logs
docker compose logs backend --tail=50

# Frontend logs
docker compose logs frontend --tail=50

# Database logs
docker compose logs db --tail=50
```

---

### 5. Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| "Cannot connect to database" | Run migration: `docker compose exec backend uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` |
| 401 Unauthorized errors | Ensure login token is valid, check expiration |
| CORS errors | Verify frontend requests match allowed origins |
| Build errors in Docker | Check `docker-compose.yml` and individual Dockerfiles |

---

### Testing Status

- [x] Containers build successfully
- [x] All containers start without errors
- [ ] API health endpoints verified
- [ ] Frontend loads in browser
- [ ] User registration works
- [ ] Login/Authentication works
- [ ] Movie CRUD operations work
- [ ] Review functionality works
- [ ] Data persists in PostgreSQL

---

### Notes & Observations

Document any bugs, quirks, or improvements discovered during testing here.
