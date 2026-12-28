# The Fellowship of the Reel 🎬

A self-hosted movie club web application for sharing movies among invite-only members. Track what you've watched, rate films blindly, and discover new movies with your fellowship!

## Features

- **Invite-only membership**: Admin can manage and invite members
- **Shared movie lists**: Import from TMDB with automatic metadata fetching
- **Blind ratings**: Rate 1-10 without seeing others' ratings until you submit yours
- **Watch status tracking**: Members track watched status independently
- **Reviews**: Submit up to 140-character reviews for movies
- **Skip logs**: See who added/watched/rated/skipped each movie
- **Spin the wheel**: Random movie picker for movie nights
- **Notifications**: Configurable alerts for new movies, ratings, and reviews
- **Responsive design**: Works on desktop and mobile devices
- **PWA support**: Install to home screen for offline functionality

## Tech Stack

- **Backend**: FastAPI (Python) + Alembic for migrations
- **Frontend**: Vue 3 + TypeScript + Tailwind CSS
- **Database**: PostgreSQL
- **Deployment**: Docker Compose with Nginx reverse proxy

## Quick Start

### Development Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd lotr
   ```

2. **Start services:**
   ```bash
   docker-compose up -d
   ```

3. **Access the application:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - Admin panel: http://localhost:8000/docs (API docs)

4. **Create admin user:**
   Visit http://localhost:3000 and register with a special username like "admin" to get admin privileges, or use the provided script.

### Production Deployment

#### Using Docker Compose

1. **Build and start all services:**
   ```bash
   docker-compose up -d --build
   ```

2. **Configure environment variables** (optional):
   Edit `.env` file to customize:
   - `DATABASE_URL`: PostgreSQL connection string
   - `TMDB_API_KEY`: Your TMDB API key for metadata fetching
   - `SECRET_KEY`: For JWT/session security

3. **Set up Nginx reverse proxy:**
   Configure your Nginx to proxy:
   - Frontend traffic (port 80) → frontend service (port 80)
   - API traffic (port 8000) → backend service (port 8000)

#### Alternative: Standalone Deployment

If you don't want to use Docker, you can run the services individually:

1. **Backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   source venv/bin/activate
   fastapi run main.py --reload --port 8000
   ```

2. **Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Database:**
   Use PostgreSQL locally or remote host, then update `backend/db/config.py`

## Usage Guide

### Admin Tasks

1. **Invite new members:**
   - Navigate to admin panel
   - Generate invite links/codes
   - Send invites to potential members

2. **Manage members:**
   - View all registered members
   - Remove inactive users
   - Reset passwords if needed

3. **Add movies:**
   - Search TMDB for movies
   - Auto-import metadata and artwork
   - Edit or delete as needed

### Member Tasks

1. **Browse movies:**
   - View all movies in the collection
   - Filter by release date, title, etc.
   - See who has watched/rated each movie

2. **Rate a movie:**
   - Submit your 1-10 rating
   - Leave a short review (max 140 chars)
   - Your rating is blind until submitted

3. **Mark as watched:**
   - Toggle watch status
   - Your status is independent from others

4. **Skip movies:**
   - Use "spin the wheel" for random picks
   - Skip if you don't want to watch
   - See why others skipped it

## API Documentation

Visit http://localhost:8000/docs for interactive Swagger UI with all endpoints documented.

### Key Endpoints

- `GET /movies` - List all movies
- `POST /movies` - Add a new movie
- `PUT /movies/{id}` - Update a movie
- `DELETE /movies/{id}` - Delete a movie
- `POST /movies/{id}/ratings` - Submit rating
- `POST /movies/{id}/skip` - Skip a movie

## Configuration

### Environment Variables

Create a `.env` file in the root directory:

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/fellowship

# TMDB API Key (optional, for auto-fetching metadata)
TMDB_API_KEY=your_api_key_here

# Application
SECRET_KEY=your_secret_key_here
DEBUG=True

# Admin
ADMIN_EMAIL=admin@fellowship.com
```

### Docker Environment

The `docker-compose.yml` expects a `.env` file in the project root. Copy the example:

```bash
cp .env.example .env
```

Then edit with your values.

## Troubleshooting

### Database connection errors

Check that PostgreSQL is running and accessible:
```bash
docker-compose ps
docker logs fellowship_db
```

### CORS errors

Ensure frontend is configured to point to backend URL. Update `frontend/.env`:
```
VITE_API_URL=http://localhost:8000
```

### Nginx proxy issues

Check Nginx configuration and logs:
```bash
sudo nginx -t
sudo docker-compose logs -f fellowship_nginx
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - See LICENSE file for details

## Credits

Built with ❤️ for movie lovers everywhere!

Inspired by The Fellowship of the Ring, but focused on movies instead of Middle-earth adventures. 🧙‍♂️🎬
