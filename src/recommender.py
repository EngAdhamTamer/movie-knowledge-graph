"""
Movie recommendation engine using graph-based algorithms
"""
from typing import List, Dict, Optional
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from config import config
import logging

logging.basicConfig(level=config.LOG_LEVEL)
logger = logging.getLogger(__name__)


class MovieRecommender:
    """Generates movie recommendations using graph queries"""
    
    def __init__(self, graph_builder):
        """
        Initialize recommender with graph builder
        
        Args:
            graph_builder: MovieGraphBuilder instance
        """
        self.graph = graph_builder.graph
    
    def recommend_by_genre(self, genre: str, limit: int = 10, 
                          min_rating: float = 7.0) -> List[Dict]:
        """
        Recommend movies by genre
        
        Args:
            genre: Genre name
            limit: Number of recommendations
            min_rating: Minimum rating threshold
        
        Returns:
            List of recommended movies
        """
        try:
            query = """
            MATCH (m:Movie)-[:HAS_GENRE]->(g:Genre {name: $genre})
            WHERE m.rating >= $min_rating
            RETURN m.title as title, 
                   m.year as year, 
                   m.rating as rating,
                   m.overview as overview
            ORDER BY m.rating DESC
            LIMIT $limit
            """
            
            params = {
                "genre": genre,
                "min_rating": min_rating,
                "limit": limit
            }
            
            result = self.graph.query(query, params)
            
            recommendations = []
            for record in result.result_set:
                recommendations.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2],
                    "overview": record[3]
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error in genre recommendations: {e}")
            return []
    
    def recommend_by_actor(self, actor_name: str, limit: int = 10) -> List[Dict]:
        """
        Recommend movies featuring a specific actor
        
        Args:
            actor_name: Actor's name
            limit: Number of recommendations
        
        Returns:
            List of recommended movies
        """
        try:
            query = """
            MATCH (a:Actor)-[:ACTED_IN]->(m:Movie)
            WHERE toLower(a.name) CONTAINS toLower($actor_name)
            RETURN m.title as title,
                   m.year as year,
                   m.rating as rating,
                   m.overview as overview,
                   a.name as actor
            ORDER BY m.rating DESC
            LIMIT $limit
            """
            
            params = {
                "actor_name": actor_name,
                "limit": limit
            }
            
            result = self.graph.query(query, params)
            
            recommendations = []
            for record in result.result_set:
                recommendations.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2],
                    "overview": record[3],
                    "actor": record[4]
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error in actor recommendations: {e}")
            return []
    
    def recommend_by_director(self, director_name: str, limit: int = 10) -> List[Dict]:
        """
        Recommend movies by a specific director
        
        Args:
            director_name: Director's name
            limit: Number of recommendations
        
        Returns:
            List of recommended movies
        """
        try:
            query = """
            MATCH (d:Director)-[:DIRECTED]->(m:Movie)
            WHERE toLower(d.name) CONTAINS toLower($director_name)
            RETURN m.title as title,
                   m.year as year,
                   m.rating as rating,
                   m.overview as overview,
                   d.name as director
            ORDER BY m.rating DESC
            LIMIT $limit
            """
            
            params = {
                "director_name": director_name,
                "limit": limit
            }
            
            result = self.graph.query(query, params)
            
            recommendations = []
            for record in result.result_set:
                recommendations.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2],
                    "overview": record[3],
                    "director": record[4]
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error in director recommendations: {e}")
            return []
    
    def recommend_similar_movies(self, movie_title: str, limit: int = 10) -> List[Dict]:
        """
        Recommend movies similar to a given movie based on shared attributes
        
        Args:
            movie_title: Title of the movie to find similar movies for
            limit: Number of recommendations
        
        Returns:
            List of similar movies with similarity scores
        """
        try:
            # Find movies with shared actors, directors, and genres
            query = """
            MATCH (m1:Movie)
            WHERE toLower(m1.title) CONTAINS toLower($movie_title)
            
            OPTIONAL MATCH (m1)-[:HAS_GENRE]->(g:Genre)<-[:HAS_GENRE]-(m2:Movie)
            WITH m1, m2, count(DISTINCT g) as shared_genres
            
            OPTIONAL MATCH (m1)<-[:ACTED_IN]-(a:Actor)-[:ACTED_IN]->(m2)
            WHERE m1 <> m2
            WITH m1, m2, shared_genres, count(DISTINCT a) as shared_actors
            
            OPTIONAL MATCH (m1)<-[:DIRECTED]-(d:Director)-[:DIRECTED]->(m2)
            WITH m1, m2, shared_genres, shared_actors, count(DISTINCT d) as shared_directors
            
            WHERE shared_genres > 0 OR shared_actors > 0 OR shared_directors > 0
            WITH m2, 
                 (shared_genres * 2 + shared_actors * 3 + shared_directors * 5) as similarity_score
            
            RETURN m2.title as title,
                   m2.year as year,
                   m2.rating as rating,
                   m2.overview as overview,
                   similarity_score
            ORDER BY similarity_score DESC, m2.rating DESC
            LIMIT $limit
            """
            
            params = {
                "movie_title": movie_title,
                "limit": limit
            }
            
            result = self.graph.query(query, params)
            
            recommendations = []
            for record in result.result_set:
                recommendations.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2],
                    "overview": record[3],
                    "similarity_score": record[4]
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error in similar movie recommendations: {e}")
            return []
    
    def recommend_by_collaboration(self, actor1: str, actor2: str, 
                                   limit: int = 10) -> List[Dict]:
        """
        Find movies where two actors worked together
        
        Args:
            actor1: First actor's name
            actor2: Second actor's name
            limit: Number of movies to return
        
        Returns:
            List of movies both actors appeared in
        """
        try:
            query = """
            MATCH (a1:Actor)-[:ACTED_IN]->(m:Movie)<-[:ACTED_IN]-(a2:Actor)
            WHERE toLower(a1.name) CONTAINS toLower($actor1)
              AND toLower(a2.name) CONTAINS toLower($actor2)
            RETURN m.title as title,
                   m.year as year,
                   m.rating as rating,
                   a1.name as actor1_name,
                   a2.name as actor2_name
            ORDER BY m.rating DESC
            LIMIT $limit
            """
            
            params = {
                "actor1": actor1,
                "actor2": actor2,
                "limit": limit
            }
            
            result = self.graph.query(query, params)
            
            movies = []
            for record in result.result_set:
                movies.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2],
                    "actor1": record[3],
                    "actor2": record[4]
                })
            
            return movies
            
        except Exception as e:
            logger.error(f"Error finding collaborations: {e}")
            return []
    
    def get_actor_network(self, actor_name: str, depth: int = 2) -> List[Dict]:
        """
        Get network of actors who worked with the given actor
        
        Args:
            actor_name: Actor's name
            depth: How many degrees of separation
        
        Returns:
            List of connected actors
        """
        try:
            if depth == 1:
                query = """
                MATCH (a1:Actor)-[:ACTED_IN]->(m:Movie)<-[:ACTED_IN]-(a2:Actor)
                WHERE toLower(a1.name) CONTAINS toLower($actor_name)
                  AND a1 <> a2
                RETURN DISTINCT a2.name as actor, count(m) as movies_together
                ORDER BY movies_together DESC
                LIMIT 20
                """
            else:
                query = """
                MATCH path = (a1:Actor)-[:ACTED_IN*..4]-(a2:Actor)
                WHERE toLower(a1.name) CONTAINS toLower($actor_name)
                  AND a1 <> a2
                  AND length(path) <= $depth * 2
                RETURN DISTINCT a2.name as actor, length(path) as distance
                ORDER BY distance, actor
                LIMIT 20
                """
            
            params = {
                "actor_name": actor_name,
                "depth": depth
            }
            
            result = self.graph.query(query, params)
            
            network = []
            for record in result.result_set:
                network.append({
                    "actor": record[0],
                    "connection_strength": record[1]
                })
            
            return network
            
        except Exception as e:
            logger.error(f"Error getting actor network: {e}")
            return []
    
    def get_top_rated_movies(self, limit: int = 10, 
                            min_votes: int = 100) -> List[Dict]:
        """
        Get top rated movies overall
        
        Args:
            limit: Number of movies to return
            min_votes: Minimum number of votes (if available)
        
        Returns:
            List of top rated movies
        """
        try:
            query = """
            MATCH (m:Movie)
            WHERE m.rating IS NOT NULL
            RETURN m.title as title,
                   m.year as year,
                   m.rating as rating,
                   m.overview as overview
            ORDER BY m.rating DESC
            LIMIT $limit
            """
            
            result = self.graph.query(query, {"limit": limit})
            
            movies = []
            for record in result.result_set:
                movies.append({
                    "title": record[0],
                    "year": record[1],
                    "rating": record[2],
                    "overview": record[3]
                })
            
            return movies
            
        except Exception as e:
            logger.error(f"Error getting top rated movies: {e}")
            return []


if __name__ == "__main__":
    from graph_builder import MovieGraphBuilder
    
    # Example usage
    builder = MovieGraphBuilder()
    recommender = MovieRecommender(builder)
    
    print("✅ Recommender ready!")