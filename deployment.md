# The Fellowship of the Reel - Deployment Guide

## Overview

The Fellowship of the Reel is a self-hosted movie club web application for sharing movies among invite-only members with TMDB integration, blind ratings, and social features.

## Prerequisites

### Docker Deployment Requirements
- Docker Engine 20.10+ installed
- Docker Compose installed
- At least 512MB RAM
- Network access to pull images

---

## Docker Deployment

### Quick Start

```bash
# Copy environment variables and configure
cp backend/.env.example backend/.env
nano backend/.env  # Edit with your settings

# Start all services with Docker Compose
docker-compose up -d

# Wait for services to initialize (about 2 minutes)
sleep 120

# Verify services are healthy
curl http://localhost:8000/health

# Access the application
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
```

### Environment Variables

Edit `backend/.env`:

```bash
# Database (PostgreSQL)
POSTGRES_DB=fellowship
POSTGRES_USER=user
POSTGRES_PASSWORD=your_secure_password_here

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# JWT Settings (generate with python -c "import jwt; print(jwt.encode({'admin':True},'secret',algorithm='HS256'))")
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Optional: TMDB API Key (for movie metadata fetching)
TMDB_API_KEY=your_tmdb_api_key_here
```

### Docker Compose Services

The `docker-compose.yml` includes:
- **PostgreSQL**: Database service on port 5432
- **Backend**: FastAPI application on port 8000
- **Frontend**: Vite dev server (or production build) on port 3000
- **Nginx**: Reverse proxy and static file serving

### Production Build for Frontend

For production deployment, build the frontend separately:

```bash
docker-compose exec frontend npm install
docker-compose exec frontend npm run build
```

The built files will be in `frontend/dist/` and served by Nginx.

---

## Initial Administration

### Create First Admin User

Before inviting other members, you need to create an admin account:

#### Option A: Using the initialization script (Docker)

```bash
docker-compose exec backend python scripts/init_admin.py
```

Follow the prompts to set email, password, and display name.

#### Option B: Manual setup for development

1. Start the backend without database migrations:
   ```bash
   # Comment out migration check in main.py temporarily or run:
   python -c "from db.models import User; from sqlmodel import Session; from db.database import get_engine; engine = get_engine(); conn = engine.connect(); conn.execute('INSERT INTO users (email, username, password, display_name, is_active, is_admin) VALUES (%s, %s, %s, %s, %s, %s)', ('admin@fellowship.local', 'admin', 'password', 'Admin User', True, True)); conn.commit();"
   ```

2. Or simply skip migration check by modifying `backend/main.py`:
   ```python
   # In the health check or startup event:
   try:
       from db.database import init_db_tables
       init_db_tables()
   except:  # Ignore if tables exist
       pass
   ```

### Admin Dashboard Access

After creating the admin user, you can invite other members via the API:

```bash
# Get admin token
curl -X POST http://localhost:8000/auth/login \
  -d "username=admin@example.com&password=AdminPassword123"

# Invite a new member
curl -X POST http://localhost:8000/admin/invite \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email": "friend@example.com"}'
```

---

## API Endpoints Reference

### Authentication

- `POST /auth/register` - Register new account (invite-only for non-admins)
- `POST /auth/login` - Login and get JWT token
- `GET /auth/me` - Get current user info

### Admin Endpoints

- `GET /admin/invites` - List pending invites
- `POST /admin/invites/{invite_id}/accept` - Accept invite (with email verification)
- `POST /admin/invite` - Create new invite for member
- `DELETE /admin/invites/{invite_id}` - Reject invite

### Movies

- `GET /movies` - List all movies with TMDB metadata
- `POST /movies` - Add new movie (manual entry or IMDB search)
- `DELETE /movies/{movie_id}` - Remove movie

### Ratings & Reviews

- `GET /ratings/movie_id` - Get ratings for a specific movie (blind until rated by user)
- `POST /ratings/movie_id/submit` - Submit rating and review
- `GET /ratings/reviews?movie_id=X&offset=Y` - Paginated reviews

### Skip Logs

- `POST /skips/movies/{movie_id}/skip` - Mark movie as skipped
- `GET /skips/users/{user_id}` - Get user's skip history

---

## Troubleshooting

### Port Already in Use

If ports 8000, 3000, or 5432 are already in use:

```bash
# Check what's using port 8000
sudo lsof -i :8000

# Find the process and kill it
kill -9 <PID>

# Or modify docker-compose.yml to use different ports
```

### Database Connection Issues

```bash
# Check PostgreSQL logs
docker-compose logs db

# Verify database is accessible
docker-compose exec db psql -U user -d fellowship -c "SELECT version();"

# Reset database (last resort)
docker-compose down -v  # Removes volumes
docker-compose up -d
```

### CORS Errors in Browser

Update `backend/.env`:
```bash
CORS_ORIGINS=http://localhost:5173,http://localhost:5174,http://your-frontend-domain.com
```

Restart backend after changing CORS settings.

### Frontend Not Loading

1. Clear browser cache
2. Check `frontend/build` exists for production builds
3. Verify `docker-compose.yml` points to correct build path

---

## Production Deployment Checklist

Before deploying to production:

- [ ] Set strong passwords in `.env` file
- [ ] Generate secure SECRET_KEY
- [ ] Configure CORS_ORIGINS with production URLs only
- [ ] Enable HTTPS (update Nginx config if using reverse proxy)
- [ ] Build frontend with `npm run build` for production
- [ ] Remove debug logging from backend
- [ ] Set up database backups
- [ ] Configure TMDB API key for live movie data
- [ ] Review and restrict environment variable exposure

---

## Development Workflow

### Hot Reload Setup

For development, start services with hot reload:

```bash
# Start backend with hot reload
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Start frontend dev server
cd frontend && npm run dev
```

Both will automatically reload when code changes.

### Database Migrations for Development

```bash
# Run migrations manually
alembic upgrade head

# Check migration status
alembic current
```

---

## Support & Contributing

For issues, questions, or contributions:
- Check the GitHub repository
- Review API documentation at `/docs`
- See README.md for more information
