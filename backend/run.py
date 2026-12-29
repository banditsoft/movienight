#!/usr/bin/env python3
"""Local development runner for the Film Club App backend."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
