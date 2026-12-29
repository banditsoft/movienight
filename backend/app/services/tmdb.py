"""Async TMDB v3 REST client using httpx."""
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.services.helpers import extract_year

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_W500 = "https://image.tmdb.org/t/p/w500"
TMDB_IMAGE_ORIGINAL = "https://image.tmdb.org/t/p/original"


def _poster(path: Optional[str]) -> Optional[str]:
    return f"{TMDB_IMAGE_W500}{path}" if path else None


def _backdrop(path: Optional[str]) -> Optional[str]:
    return f"{TMDB_IMAGE_ORIGINAL}{path}" if path else None


class TMDBError(Exception):
    """Raised when TMDB API requests fail."""


async def search_tmdb_movies(query: str, limit: int = 12) -> List[Dict[str, Any]]:
    settings = get_settings()
    if not settings.tmdb_configured:
        return []

    params = {
        "api_key": settings.tmdb_api_key,
        "query": query,
        "include_adult": "false",
        "language": "en-US",
        "page": 1,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{TMDB_BASE_URL}/search/movie", params=params)
            resp.raise_for_status()
            payload = resp.json()
    except httpx.HTTPError as exc:
        raise TMDBError(f"TMDB search failed: {exc}") from exc

    results: List[Dict[str, Any]] = []
    for item in payload.get("results", [])[:limit]:
        release_date = item.get("release_date") or None
        results.append({
            "tmdb_id": item["id"],
            "title": item.get("title") or item.get("original_title") or "Untitled",
            "original_title": item.get("original_title"),
            "release_date": release_date,
            "release_year": extract_year(release_date),
            "overview": item.get("overview") or None,
            "poster_url": _poster(item.get("poster_path")),
            "tmdb_rating": round(float(item["vote_average"]), 1) if item.get("vote_average") else None,
        })
    return results


async def get_tmdb_movie_details(tmdb_id: int) -> Dict[str, Any]:
    settings = get_settings()
    if not settings.tmdb_configured:
        raise TMDBError("TMDB API key is not configured")

    params = {
        "api_key": settings.tmdb_api_key,
        "language": "en-US",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{TMDB_BASE_URL}/movie/{tmdb_id}", params=params)
            if resp.status_code == 404:
                raise TMDBError("Movie not found on TMDB")
            resp.raise_for_status()
            item = resp.json()
    except httpx.HTTPError as exc:
        raise TMDBError(f"TMDB lookup failed: {exc}") from exc

    release_date = item.get("release_date") or None
    genres = [g["name"] for g in item.get("genres", []) if isinstance(g, dict) and g.get("name")]
    return {
        "tmdb_id": item["id"],
        "title": item.get("title") or item.get("original_title") or "Untitled",
        "original_title": item.get("original_title"),
        "release_date": release_date,
        "release_year": extract_year(release_date),
        "overview": item.get("overview") or None,
        "poster_url": _poster(item.get("poster_path")),
        "backdrop_url": _backdrop(item.get("backdrop_path")),
        "genres": genres,
        "runtime": item.get("runtime") or None,
        "imdb_id": item.get("imdb_id") or None,
        "tmdb_rating": round(float(item["vote_average"]), 1) if item.get("vote_average") else None,
    }
