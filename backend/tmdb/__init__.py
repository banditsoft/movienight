"""TMDB (The Movie Database) Integration."""
from tmdbv3api import TMDBv3, Movie, Person

app = TMDBv3(
    api_key="YOUR_API_KEY_HERE",  # To be set from environment variable
    base_url="https://api.themoviedb.org/3",
    language="en-US"
)
