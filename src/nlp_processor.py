"""
NLP processor for extracting entities and generating embeddings
"""
import spacy
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Set
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from config import config
import logging

logging.basicConfig(level=config.LOG_LEVEL)
logger = logging.getLogger(__name__)


class NLPProcessor:
    """Handles NLP tasks for movie data"""
    
    def __init__(self):
        """Initialize NLP models"""
        try:
            self.nlp = spacy.load(config.SPACY_MODEL)
            logger.info(f"Loaded spaCy model: {config.SPACY_MODEL}")
        except OSError:
            logger.error(f"spaCy model not found. Run: python -m spacy download {config.SPACY_MODEL}")
            raise
        
        try:
            self.sentence_model = SentenceTransformer(config.SENTENCE_TRANSFORMER_MODEL)
            logger.info(f"Loaded sentence transformer: {config.SENTENCE_TRANSFORMER_MODEL}")
        except Exception as e:
            logger.error(f"Failed to load sentence transformer: {e}")
            raise
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Extract named entities from text
        
        Args:
            text: Input text to process
        
        Returns:
            Dictionary with entity types as keys and lists of entities as values
        """
        if not text:
            return {}
        
        doc = self.nlp(text)
        
        entities = {
            "PERSON": [],
            "ORG": [],
            "GPE": [],  # Geopolitical entity (countries, cities)
            "EVENT": [],
            "WORK_OF_ART": [],
            "DATE": []
        }
        
        for ent in doc.ents:
            if ent.label_ in entities:
                entities[ent.label_].append(ent.text)
        
        # Remove duplicates while preserving order
        for key in entities:
            entities[key] = list(dict.fromkeys(entities[key]))
        
        return entities
    
    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """
        Extract important keywords from text using POS tagging
        
        Args:
            text: Input text
            top_n: Number of top keywords to return
        
        Returns:
            List of keywords
        """
        if not text:
            return []
        
        doc = self.nlp(text)
        
        # Extract nouns and proper nouns
        keywords = []
        for token in doc:
            if token.pos_ in ["NOUN", "PROPN"] and not token.is_stop:
                keywords.append(token.lemma_.lower())
        
        # Count frequency and return top N
        from collections import Counter
        keyword_counts = Counter(keywords)
        
        return [word for word, count in keyword_counts.most_common(top_n)]
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate semantic embedding for text
        
        Args:
            text: Input text
        
        Returns:
            Embedding vector as list of floats
        """
        if not text:
            return []
        
        embedding = self.sentence_model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate semantic similarity between two texts
        
        Args:
            text1: First text
            text2: Second text
        
        Returns:
            Similarity score between 0 and 1
        """
        from sklearn.metrics.pairwise import cosine_similarity
        import numpy as np
        
        emb1 = np.array(self.generate_embedding(text1)).reshape(1, -1)
        emb2 = np.array(self.generate_embedding(text2)).reshape(1, -1)
        
        similarity = cosine_similarity(emb1, emb2)[0][0]
        return float(similarity)
    
    def extract_themes(self, text: str) -> List[str]:
        """
        Extract thematic elements from movie plot
        
        Args:
            text: Movie plot or overview
        
        Returns:
            List of themes
        """
        themes = []
        
        # Define theme keywords
        theme_keywords = {
            "love": ["love", "romance", "relationship", "heart"],
            "action": ["fight", "battle", "war", "combat", "chase"],
            "mystery": ["mystery", "secret", "detective", "investigation"],
            "revenge": ["revenge", "vengeance", "payback"],
            "survival": ["survive", "survival", "escape"],
            "family": ["family", "parent", "child", "brother", "sister"],
            "friendship": ["friend", "friendship", "companion"],
            "betrayal": ["betray", "betrayal", "deceive"],
            "redemption": ["redeem", "redemption", "forgive"],
            "coming_of_age": ["grow", "youth", "teenager", "childhood"]
        }
        
        text_lower = text.lower()
        doc = self.nlp(text_lower)
        lemmas = [token.lemma_ for token in doc]
        
        for theme, keywords in theme_keywords.items():
            if any(keyword in lemmas or keyword in text_lower for keyword in keywords):
                themes.append(theme)
        
        return themes
    
    def process_movie_overview(self, overview: str) -> Dict:
        """
        Complete NLP processing for movie overview
        
        Args:
            overview: Movie plot/overview text
        
        Returns:
            Dictionary containing all extracted information
        """
        if not overview:
            return {
                "entities": {},
                "keywords": [],
                "themes": [],
                "embedding": []
            }
        
        return {
            "entities": self.extract_entities(overview),
            "keywords": self.extract_keywords(overview),
            "themes": self.extract_themes(overview),
            "embedding": self.generate_embedding(overview)
        }
    
    def find_similar_plots(self, target_plot: str, 
                          candidate_plots: List[str], 
                          threshold: float = 0.7) -> List[tuple]:
        """
        Find plots similar to target plot
        
        Args:
            target_plot: The plot to compare against
            candidate_plots: List of plots to compare
            threshold: Minimum similarity score
        
        Returns:
            List of (index, similarity_score) tuples
        """
        target_emb = self.generate_embedding(target_plot)
        similar_plots = []
        
        for idx, plot in enumerate(candidate_plots):
            similarity = self.calculate_similarity(target_plot, plot)
            if similarity >= threshold:
                similar_plots.append((idx, similarity))
        
        # Sort by similarity score descending
        similar_plots.sort(key=lambda x: x[1], reverse=True)
        
        return similar_plots


if __name__ == "__main__":
    # Example usage
    processor = NLPProcessor()
    
    sample_text = """
    A thief who steals corporate secrets through the use of dream-sharing technology 
    is given the inverse task of planting an idea into the mind of a C.E.O., 
    but his tragic past may doom the project and his team to disaster.
    """
    
    print("Processing movie overview...")
    result = processor.process_movie_overview(sample_text)
    
    print(f"\nEntities: {result['entities']}")
    print(f"\nKeywords: {result['keywords']}")
    print(f"\nThemes: {result['themes']}")
    print(f"\nEmbedding dimension: {len(result['embedding'])}")