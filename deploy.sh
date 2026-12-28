#!/bin/bash
# Deployment script for The Fellowship of the Reel
# This script sets up and starts all services

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${PROJECT_DIR}/.env"

echo "🎬 The Fellowship of the Reel - Deployment Script"
echo "=================================================="
echo ""

# Check if .env exists, create if not
if [ ! -f "$ENV_FILE" ]; then
    echo "⚠️  No .env file found. Creating default configuration..."
    cat > "$ENV_FILE" << 'EOF'
# Database Configuration
DATABASE_URL=postgresql://user:secret@localhost:5432/fellowship

# TMDB API Key (optional, for auto-fetching metadata)
TMDB_API_KEY=your_api_key_here

# Application Security
SECRET_KEY=change_this_to_a_random_secret_key_in_production

# Admin Settings
ADMIN_EMAIL=admin@fellowship.com

# CORS Origins
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Debug Mode (set to False in production)
DEBUG=True
EOF
    echo "✅ Created default .env file"
else
    echo "✅ Using existing .env file"
fi

echo ""
echo "📦 Checking Python dependencies..."

# Create virtual environment if it doesn't exist
if [ ! -d "${PROJECT_DIR}/backend/venv" ]; then
    echo "🔧 Creating virtual environment..."
    python3 -m venv "${PROJECT_DIR}/backend/venv"
fi

# Activate virtual environment and install dependencies
source "${PROJECT_DIR}/backend/venv/bin/activate"
pip install --upgrade pip > /dev/null 2>&1

echo "📥 Installing backend dependencies..."
pip install -r "${PROJECT_DIR}/backend/requirements.txt" > "${PROJECT_DIR}/backend/pip.log" 2>&1
if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed successfully"
else
    echo "⚠️  Some packages may have failed to install. Check pip.log for details."
    cat "${PROJECT_DIR}/backend/pip.log"
fi

echo ""
echo "🐘 Checking PostgreSQL..."

# Try to connect to existing PostgreSQL or create data directory
mkdir -p "${PROJECT_DIR}/data/db"

# Test database connection
if command -v psql &> /dev/null; then
    echo "📊 Testing database connection..."
    PGPASSWORD=secret psql "$DATABASE_URL" -c "SELECT 1" > /dev/null 2>&1 || {
        echo "⚠️  PostgreSQL not accessible. Running without database migrations."
        echo "   Please ensure PostgreSQL is running and DATABASE_URL is correct."
    }
else
    echo "⚠️  psql not available, skipping direct database test"
fi

echo ""
echo "🌐 Starting Uvicorn backend server..."

# Start the backend
cd "${PROJECT_DIR}/backend"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload > "${PROJECT_DIR}/backend/backend.log" 2>&1 &
BACKEND_PID=$!

echo "✅ Backend server started (PID: ${BACKEND_PID})"
echo "📡 Access backend at: http://localhost:8000"
echo "🔍 API documentation: http://localhost:8000/docs"

echo ""
echo "⏳ Waiting for backend to initialize..."
sleep 5

# Test health endpoint
echo ""
echo "🧪 Testing health endpoint..."
curl -s http://localhost:8000/health || echo "Backend may need more time to start"

echo ""
echo "=================================================="
echo "✅ Deployment complete!"
echo "=================================================="
echo ""
echo "Next steps:"
echo "1. Visit http://localhost:8000/docs to see API documentation"
echo "2. Check the backend logs: tail -f ${PROJECT_DIR}/backend/backend.log"
echo "3. Stop with: kill ${BACKEND_PID}"
echo "4. For production, use Docker Compose instead"
