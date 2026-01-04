"""
Data collector for fetching movie data from TMDb API
"""
import requests
import time
from typing import List, Dict, Optional
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from config import config
import logging

logging.basicConfig(level=config.LOG_LEVEL)
logger = logging.getLogger(__name__)


class TMDbCollector:
    """Collects movie data from The Movie Database (TMDb) API"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or config.TMDB_API_KEY
        self.base_url = config.TMDB_BASE_URL
        
        if not self.api_key:
            raise ValueError("TMDb API key is required. Get one at https://www.themoviedb.org/settings/api")
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        """Make API request with error handling"""
        if params is None:
            params = {}
        
        params["api_key"] = self.api_key
        url = f"{self.base_url}/{endpoint}"
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            return {}
    
    def search_movies(self, query: str, page: int = 1) -> List[Dict]:
        """Search for movies by query"""
        endpoint = "search/movie"
        params = {"query": query, "page": page, "language": "en-US"}
        
        data = self._make_request(endpoint, params)
        return data.get("results", [])
    
    def get_movie_details(self, movie_id: int) -> Dict:
        """Get detailed information about a specific movie"""
        endpoint = f"movie/{movie_id}"
        params = {"append_to_response": "credits,keywords"}
        
        return self._make_request(endpoint, params)
    
    def get_popular_movies(self, page: int = 1) -> List[Dict]:
        """Get popular movies"""
        endpoint = "movie/popular"
        params = {"page": page, "language": "en-US"}
        
        data = self._make_request(endpoint, params)
        return data.get("results", [])
    
    def get_top_rated_movies(self, page: int = 1) -> List[Dict]:
        """Get top rated movies"""
        endpoint = "movie/top_rated"
        params = {"page": page, "language": "en-US"}
        
        data = self._make_request(endpoint, params)
        return data.get("results", [])
    
    def fetch_movies_batch(self, category: str = "popular", 
                          num_movies: int = 100) -> List[Dict]:
        """
        Fetch a batch of movies with full details
        
        Args:
            category: 'popular', 'top_rated', or search query
            num_movies: Number of movies to fetch
        
        Returns:
            List of movie dictionaries with full details
        """
        movies = []
        pages_needed = (num_movies // 20) + 1
        
        logger.info(f"Fetching {num_movies} {category} movies...")
        
        for page in range(1, pages_needed + 1):
            if category == "popular":
                results = self.get_popular_movies(page)
            elif category == "top_rated":
                results = self.get_top_rated_movies(page)
            else:
                results = self.search_movies(category, page)
            
            for movie in results[:num_movies - len(movies)]:
                try:
                    # Get full details including cast and crew
                    details = self.get_movie_details(movie["id"])
                    
                    if details:
                        # Filter out TV shows - only add if it has a valid runtime
                        # TV shows often have runtime=0 or missing runtime field
                        runtime = details.get("runtime")
                        if runtime and runtime > 0:
                            movies.append(details)
                            logger.debug(f"Fetched: {details.get('title', 'Unknown')}")
                        else:
                            logger.debug(f"Skipped TV show: {details.get('title', 'Unknown')}")
                    
                    # Rate limiting
                    time.sleep(0.25)
                    
                except Exception as e:
                    logger.error(f"Error fetching movie {movie.get('id')}: {e}")
                    continue
                
                if len(movies) >= num_movies:
                    break
            
            if len(movies) >= num_movies:
                break
        
        logger.info(f"Successfully fetched {len(movies)} movies")
        return movies
    
    def extract_actors(self, movie_details: Dict, max_actors: int = 10) -> List[Dict]:
        """Extract actor information from movie details"""
        credits = movie_details.get("credits", {})
        cast = credits.get("cast", [])[:max_actors]
        
        actors = []
        for actor in cast:
            actors.append({
                "id": actor.get("id"),
                "name": actor.get("name"),
                "character": actor.get("character"),
                "order": actor.get("order")
            })
        
        return actors
    
    def extract_director(self, movie_details: Dict) -> Optional[Dict]:
        """Extract director information from movie details"""
        credits = movie_details.get("credits", {})
        crew = credits.get("crew", [])
        
        for person in crew:
            if person.get("job") == "Director":
                return {
                    "id": person.get("id"),
                    "name": person.get("name")
                }
        
        return None
    
    def extract_keywords(self, movie_details: Dict) -> List[str]:
        """Extract keywords from movie details"""
        keywords = movie_details.get("keywords", {}).get("keywords", [])
        return [kw.get("name") for kw in keywords]


if __name__ == "__main__":
    # Example usage
    collector = TMDbCollector()
    
    # Fetch popular movies
    movies = collector.fetch_movies_batch("popular", num_movies=5)
    
    for movie in movies:
        print(f"\nTitle: {movie.get('title')}")
        print(f"Year: {movie.get('release_date', 'N/A')[:4]}")
        print(f"Rating: {movie.get('vote_average')}")
        print(f"Runtime: {movie.get('runtime')} minutes")
        
        director = collector.extract_director(movie)
        if director:
            print(f"Director: {director['name']}")
        
        actors = collector.extract_actors(movie, max_actors=3)
        print(f"Actors: {', '.join([a['name'] for a in actors])}")