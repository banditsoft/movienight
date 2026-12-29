"""TMDB (The Movie Database) Integration Module."""
import os
from tmdbv3api import TMDBv3, Movie, Person
from typing import Optional

# Initialize TMDB API client with configuration from environment
API_KEY = os.environ.get("TMDB_API_KEY", "YOUR_API_KEY_HERE")
BASE_URL = "https://api.themoviedb.org/3"
LANGUAGE = "en-US"

app = TMDBv3(
    api_key=API_KEY,
    base_url=BASE_URL,
    language=LANGUAGE
)


class TMDBService:
    """Service wrapper for TMDB API operations."""

    def search_movies(self, query: str, page: int = 1):
        """Search for movies by title/keyword."""
        try:
            results = app.movie.search(query=query)
            movies = []
            for item in results.page(page).result.get('results', [])[:20]:
                movies.append({
                    "id": item.id,
                    "title": item.title,
                    "overview": item.overview,
                    "release_date": item.release_date,
                    "poster_path": f"https://image.tmdb.org/t/p/w500{item.poster_path}" if item.poster_path else None,
                    "backdrop_path": f"https://image.tmdb.org/t/p/original{item.backdrop_path}" if item.backdrop_path else None,
                    "vote_average": item.vote_average,
                    "vote_count": item.vote_count,
                    "genre_ids": item.genre_ids
                })
            return movies
        except Exception as e:
            print(f"TMDB search error: {e}")
            return []

    def get_movie(self, movie_id: int):
        """Get detailed information about a movie by ID."""
        try:
            movie = app.movie.get(movie_id)
            return {
                "id": movie.id,
                "title": movie.title,
                "overview": movie.overview,
                "release_date": movie.release_date,
                "poster_path": f"https://image.tmdb.org/t/p/w500{movie.poster_path}" if movie.poster_path else None,
                "backdrop_path": f"https://image.tmdb.org/t/p/original{movie.backdrop_path}" if movie.backdrop_path else None,
                "vote_average": movie.vote_average,
                "vote_count": movie.vote_count,
                "genres": [g.name for g in movie.genres] if movie.genres else [],
                "original_language": movie.original_language,
                "runtime": movie.runtime,
            }
        except Exception as e:
            print(f"TMDB get movie error: {e}")
            return None

    def get_movie_by_tmdb_id(self, tmdb_id: int):
        """Get movie by TMDB ID."""
        try:
            movie = app.movie.get(tmdb_id)
            return {
                "id": movie.id,
                "title": movie.title,
                "overview": movie.overview,
                "release_date": movie.release_date,
                "poster_path": f"https://image.tmdb.org/t/p/w500{movie.poster_path}" if movie.poster_path else None,
                "backdrop_path": f"https://image.tmdb.org/t/p/original{movie.backdrop_path}" if movie.backdrop_path else None,
                "vote_average": movie.vote_average,
                "vote_count": movie.vote_count,
                "genres": [g.name for g in movie.genres] if movie.genres else [],
                "original_language": movie.original_language,
                "runtime": movie.runtime,
            }
        except Exception as e:
            print(f"TMDB get by TMDB ID error: {e}")
            return None

    def update_movie_poster(self, movie_id: int):
        """Fetch and update poster/backdrop paths for a movie."""
        try:
            movie = app.movie.get(movie_id)
            
            # Get poster path
            poster_path = movie.poster_path
            
            # Get backdrop path
            backdrop_path = None
            if hasattr(app, 'image'):
                images = app.image.get(movie_id)
                if images.results:
                    backdrop_path = images.results[0].file_path if hasattr(images.results[0], 'file_path') else None
                    
            return {
                "poster_path": f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None,
                "backdrop_path": f"https://image.tmdb.org/t/p/original{backdrop_path}" if backdrop_path else None
            }
        except Exception as e:
            print(f"TMDB update poster error: {e}")
            return {"poster_path": None, "backdrop_path": None}

    def search_people(self, name: str):
        """Search for actors/directors by name."""
        try:
            people = app.person.search(name=name)
            return [p.name for p in people.results]
        except Exception as e:
            print(f"TMDB search people error: {e}")
            return []

    def get_person(self, person_id: int):
        """Get detailed information about a person (actor/director)."""
        try:
            person = app.person.get(person_id)
            return {
                "id": person.id,
                "name": person.name,
                "profile_path": f"https://image.tmdb.org/t/p/w500{person.profile_path}" if person.profile_path else None,
                "known_for_department": getattr(person, 'known_for_department', ''),
            }
        except Exception as e:
            print(f"TMDB get person error: {e}")
            return None

    def search_by_tmdb_id(self, tmdb_id: int):
        """Search for a movie by any TMDB ID (falls back to get by id)."""
        movie = self.get_movie(tmdb_id)
        if movie:
            return [movie]
        
        # Try searching by various query strings
        queries = [
            f"id:{tmdb_id}",
            str(tmdb_id),
            "#",  # TMDB ID starts with '#' in some contexts
            f"#{tmdb_id}"
        ]
        
        for query in queries:
            results = self.search_movies(query)
            if results and len(results) > 0:
                return results
            
        return []
