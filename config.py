"""
Configuration settings for Movie Knowledge Graph project
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration"""
    
    # FalkorDB Settings
    FALKORDB_HOST = os.getenv("FALKORDB_HOST", "localhost")
    FALKORDB_PORT = int(os.getenv("FALKORDB_PORT", 6379))
    GRAPH_NAME = os.getenv("GRAPH_NAME", "MovieGraph")
    
    # TMDb API Settings
    TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
    TMDB_BASE_URL = "https://api.themoviedb.org/3"
    
    # NLP Settings
    SPACY_MODEL = "en_core_web_sm"
    SENTENCE_TRANSFORMER_MODEL = "all-MiniLM-L6-v2"
    
    # Application Settings
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Data Collection Settings
    MAX_MOVIES_PER_QUERY = 100
    BATCH_SIZE = 20
    
    # Recommendation Settings
    DEFAULT_RECOMMENDATION_LIMIT = 10
    SIMILARITY_THRESHOLD = 0.7
    
    # Cache Settings
    ENABLE_CACHE = True
    CACHE_TTL = 3600  # 1 hour


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    LOG_LEVEL = "DEBUG"


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    LOG_LEVEL = "WARNING"


# Select configuration based on environment
config_env = os.getenv("ENV", "development").lower()
if config_env == "production":
    config = ProductionConfig()
else:
    config = DevelopmentConfig()