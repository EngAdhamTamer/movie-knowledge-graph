"""
FalkorDB graph builder for movie knowledge graph
"""
from falkordb import FalkorDB
from typing import Dict, List, Optional
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from config import config
import logging

logging.basicConfig(level=config.LOG_LEVEL)
logger = logging.getLogger(__name__)


class MovieGraphBuilder:
    """Builds and manages the movie knowledge graph in FalkorDB"""
    
    def __init__(self, host: str = None, port: int = None, graph_name: str = None):
        """Initialize FalkorDB connection"""
        self.host = host or config.FALKORDB_HOST
        self.port = port or config.FALKORDB_PORT
        self.graph_name = graph_name or config.GRAPH_NAME
        
        try:
            self.db = FalkorDB(host=self.host, port=self.port)
            self.graph = self.db.select_graph(self.graph_name)
            logger.info(f"Connected to FalkorDB at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to FalkorDB: {e}")
            raise
    
    def create_indexes(self):
        """Create indexes for better query performance"""
        try:
            # Create indexes on frequently queried properties
            self.graph.query("CREATE INDEX ON :Movie(title)")
            self.graph.query("CREATE INDEX ON :Movie(movie_id)")
            self.graph.query("CREATE INDEX ON :Actor(name)")
            self.graph.query("CREATE INDEX ON :Director(name)")
            self.graph.query("CREATE INDEX ON :Genre(name)")
            logger.info("Indexes created successfully")
        except Exception as e:
            logger.warning(f"Index creation warning (may already exist): {e}")
    
    def add_movie(self, movie_data: Dict) -> bool:
        """
        Add a movie node to the graph
        
        Args:
            movie_data: Dictionary containing movie information
        
        Returns:
            True if successful
        """
        try:
            query = """
            MERGE (m:Movie {movie_id: $movie_id})
            SET m.title = $title,
                m.year = $year,
                m.overview = $overview,
                m.rating = $rating,
                m.runtime = $runtime,
                m.budget = $budget,
                m.revenue = $revenue
            RETURN m
            """
            
            params = {
                "movie_id": movie_data.get("id"),
                "title": movie_data.get("title", "Unknown"),
                "year": movie_data.get("release_date", "")[:4] if movie_data.get("release_date") else None,
                "overview": movie_data.get("overview", ""),
                "rating": movie_data.get("vote_average", 0.0),
                "runtime": movie_data.get("runtime", 0),
                "budget": movie_data.get("budget", 0),
                "revenue": movie_data.get("revenue", 0)
            }
            
            self.graph.query(query, params)
            logger.debug(f"Added movie: {params['title']}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding movie: {e}")
            return False
    
    def add_actor(self, actor_data: Dict) -> bool:
        """Add an actor node to the graph"""
        try:
            query = """
            MERGE (a:Actor {actor_id: $actor_id})
            SET a.name = $name
            RETURN a
            """
            
            params = {
                "actor_id": actor_data.get("id"),
                "name": actor_data.get("name")
            }
            
            self.graph.query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error adding actor: {e}")
            return False
    
    def add_director(self, director_data: Dict) -> bool:
        """Add a director node to the graph"""
        try:
            query = """
            MERGE (d:Director {director_id: $director_id})
            SET d.name = $name
            RETURN d
            """
            
            params = {
                "director_id": director_data.get("id"),
                "name": director_data.get("name")
            }
            
            self.graph.query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error adding director: {e}")
            return False
    
    def add_genre(self, genre_name: str) -> bool:
        """Add a genre node to the graph"""
        try:
            query = """
            MERGE (g:Genre {name: $name})
            RETURN g
            """
            
            self.graph.query(query, {"name": genre_name})
            return True
            
        except Exception as e:
            logger.error(f"Error adding genre: {e}")
            return False
    
    def add_acted_in_relationship(self, actor_id: int, movie_id: int, 
                                  character: str = None) -> bool:
        """Create ACTED_IN relationship between actor and movie"""
        try:
            query = """
            MATCH (a:Actor {actor_id: $actor_id})
            MATCH (m:Movie {movie_id: $movie_id})
            MERGE (a)-[r:ACTED_IN]->(m)
            SET r.character = $character
            RETURN r
            """
            
            params = {
                "actor_id": actor_id,
                "movie_id": movie_id,
                "character": character
            }
            
            self.graph.query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error adding ACTED_IN relationship: {e}")
            return False
    
    def add_directed_relationship(self, director_id: int, movie_id: int) -> bool:
        """Create DIRECTED relationship between director and movie"""
        try:
            query = """
            MATCH (d:Director {director_id: $director_id})
            MATCH (m:Movie {movie_id: $movie_id})
            MERGE (d)-[r:DIRECTED]->(m)
            RETURN r
            """
            
            params = {
                "director_id": director_id,
                "movie_id": movie_id
            }
            
            self.graph.query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error adding DIRECTED relationship: {e}")
            return False
    
    def add_genre_relationship(self, movie_id: int, genre_name: str) -> bool:
        """Create HAS_GENRE relationship between movie and genre"""
        try:
            query = """
            MATCH (m:Movie {movie_id: $movie_id})
            MATCH (g:Genre {name: $genre_name})
            MERGE (m)-[r:HAS_GENRE]->(g)
            RETURN r
            """
            
            params = {
                "movie_id": movie_id,
                "genre_name": genre_name
            }
            
            self.graph.query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error adding HAS_GENRE relationship: {e}")
            return False
    
    def add_similar_movies(self, movie_id1: int, movie_id2: int, 
                          similarity_score: float) -> bool:
        """Create SIMILAR_TO relationship between two movies"""
        try:
            query = """
            MATCH (m1:Movie {movie_id: $movie_id1})
            MATCH (m2:Movie {movie_id: $movie_id2})
            MERGE (m1)-[r:SIMILAR_TO]-(m2)
            SET r.score = $score
            RETURN r
            """
            
            params = {
                "movie_id1": movie_id1,
                "movie_id2": movie_id2,
                "score": similarity_score
            }
            
            self.graph.query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error adding SIMILAR_TO relationship: {e}")
            return False
    
    def get_movie_by_title(self, title: str) -> Optional[Dict]:
        """Find a movie by title"""
        try:
            query = """
            MATCH (m:Movie)
            WHERE toLower(m.title) CONTAINS toLower($title)
            RETURN m
            LIMIT 1
            """
            
            result = self.graph.query(query, {"title": title})
            
            if result.result_set:
                return result.result_set[0][0].properties
            return None
            
        except Exception as e:
            logger.error(f"Error finding movie: {e}")
            return None
    
    def get_actor_movies(self, actor_name: str) -> List[Dict]:
        """Get all movies for an actor"""
        try:
            query = """
            MATCH (a:Actor)-[:ACTED_IN]->(m:Movie)
            WHERE toLower(a.name) CONTAINS toLower($name)
            RETURN m.title as title, m.year as year, m.rating as rating
            ORDER BY m.rating DESC
            """
            
            result = self.graph.query(query, {"name": actor_name})
            
            movies = []
            for record in result.result_set:
                movies.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2]
                })
            
            return movies
            
        except Exception as e:
            logger.error(f"Error getting actor movies: {e}")
            return []
    
    def get_movies_by_genre(self, genre: str, limit: int = 10) -> List[Dict]:
        """Get top movies by genre"""
        try:
            query = """
            MATCH (m:Movie)-[:HAS_GENRE]->(g:Genre {name: $genre})
            RETURN m.title as title, m.year as year, m.rating as rating
            ORDER BY m.rating DESC
            LIMIT $limit
            """
            
            result = self.graph.query(query, {"genre": genre, "limit": limit})
            
            movies = []
            for record in result.result_set:
                movies.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2]
                })
            
            return movies
            
        except Exception as e:
            logger.error(f"Error getting movies by genre: {e}")
            return []
    
    def clear_graph(self):
        """Clear all data from the graph (use with caution!)"""
        try:
            self.graph.query("MATCH (n) DETACH DELETE n")
            logger.warning("Graph cleared - all data deleted")
        except Exception as e:
            logger.error(f"Error clearing graph: {e}")


if __name__ == "__main__":
    # Example usage
    builder = MovieGraphBuilder()
    
    # Create indexes
    builder.create_indexes()
    
    print("✅ GraphBuilder ready!")