"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Film Club App API",
    description="A movie club tracking app for The Lord of the Rings fans",
    version="0.1.0"
)

# Include routes
from app.routes.users import router as users_router
app.include_router(users_router)


@app.get("/")
async def read_root():
    """Health check endpoint."""
    return {"status": "ready"}


@app.get("/api/health")
async def health_check():
    """Health check endpoint for load balancers."""
    return {"status": "healthy"}
