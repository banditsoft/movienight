"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(
    title="The Fellowship of the Reel API",
    description="A movie club tracking app for The Lord of the Rings fans",
    version="0.1.0"
)

@app.get("/")
def read_root():
    """Health check endpoint."""
    return {"status": "ready"}
