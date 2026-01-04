"""
Script to populate the FalkorDB graph with movie data
"""
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from src.data_collector import TMDbCollector
from src.graph_builder import MovieGraphBuilder
from src.nlp_processor import NLPProcessor
from tqdm import tqdm
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def populate_movies(num_movies=50, categories=None):
    """
    Populate the graph database with movie data
    
    Args:
        num_movies: Number of movies to fetch per category
        categories: List of categories or search terms
    """
    if categories is None:
        categories = ["popular", "top_rated"]
    
    # Initialize components
    logger.info("Initializing components...")
    collector = TMDbCollector()
    graph_builder = MovieGraphBuilder()
    
    # Create indexes
    logger.info("Creating indexes...")
    graph_builder.create_indexes()
    
    total_movies_added = 0
    
    for category in categories:
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing category: {category}")
        logger.info(f"{'='*60}")
        
        # Fetch movies
        movies = collector.fetch_movies_batch(category, num_movies)
        
        logger.info(f"Fetched {len(movies)} movies. Adding to graph...")
        
        for movie in tqdm(movies, desc=f"Adding {category} movies"):
            try:
                # Add movie node
                graph_builder.add_movie(movie)
                movie_id = movie.get("id")
                
                # Process and add genres
                for genre in movie.get("genres", []):
                    genre_name = genre.get("name")
                    graph_builder.add_genre(genre_name)
                    graph_builder.add_genre_relationship(movie_id, genre_name)
                
                # Add actors
                actors = collector.extract_actors(movie, max_actors=10)
                for actor in actors:
                    graph_builder.add_actor(actor)
                    graph_builder.add_acted_in_relationship(
                        actor["id"], 
                        movie_id, 
                        actor.get("character")
                    )
                
                # Add director
                director = collector.extract_director(movie)
                if director:
                    graph_builder.add_director(director)
                    graph_builder.add_directed_relationship(director["id"], movie_id)
                
                total_movies_added += 1
                
            except Exception as e:
                logger.error(f"Error processing movie {movie.get('title')}: {e}")
                continue
    
    logger.info(f"\n{'='*60}")
    logger.info(f"✅ Successfully added {total_movies_added} movies to the graph!")
    logger.info(f"{'='*60}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Populate movie knowledge graph")
    parser.add_argument(
        "--movies", 
        type=int, 
        default=30, 
        help="Number of movies to fetch per category"
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        default=["popular", "top_rated"],
        help="Categories to fetch (e.g., 'popular', 'top_rated')"
    )
    
    args = parser.parse_args()
    
    logger.info("🎬 Starting database population...")
    populate_movies(args.movies, args.categories)
    
    logger.info("\n✅ Database population complete!")
    logger.info("🚀 Run the app with: streamlit run app.py")