"""
Streamlit web interface for Movie Knowledge Graph
"""
import streamlit as st
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent))

from src.graph_builder import MovieGraphBuilder
from src.recommender import MovieRecommender
from config import config

# Page configuration
st.set_page_config(
    page_title="Movie Knowledge Graph",
    page_icon="🎬",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
    }
    .movie-card {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f0f2f6;
        margin-bottom: 1rem;
    }
    .movie-title {
        font-size: 1.5rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .movie-rating {
        font-size: 1.2rem;
        color: #ff7f0e;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'graph_builder' not in st.session_state:
    try:
        st.session_state.graph_builder = MovieGraphBuilder()
        st.session_state.recommender = MovieRecommender(st.session_state.graph_builder)
    except Exception as e:
        st.error(f"Failed to connect to FalkorDB: {e}")
        st.info("Make sure FalkorDB is running: `docker run -p 6379:6379 -it --rm falkordb/falkordb:latest`")
        st.stop()

# Header
st.markdown('<div class="main-header">🎬 Movie Knowledge Graph</div>', unsafe_allow_html=True)
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Choose a feature:",
        ["🏠 Home", "🔍 Search Movies", "💡 Get Recommendations", "🌐 Explore Network", "📊 Statistics"]
    )
    
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    This app uses FalkorDB and NLP to explore movie relationships and provide intelligent recommendations.
    """)

# Home Page
if page == "🏠 Home":
    st.header("Welcome to Movie Knowledge Graph!")
    
    # Get statistics
    try:
        movie_count_result = st.session_state.graph_builder.graph.query(
            "MATCH (m:Movie) RETURN count(m) as count"
        )
        actor_count_result = st.session_state.graph_builder.graph.query(
            "MATCH (a:Actor) RETURN count(a) as count"
        )
        director_count_result = st.session_state.graph_builder.graph.query(
            "MATCH (d:Director) RETURN count(d) as count"
        )
        
        movie_count = movie_count_result.result_set[0][0] if movie_count_result.result_set else 0
        actor_count = actor_count_result.result_set[0][0] if actor_count_result.result_set else 0
        director_count = director_count_result.result_set[0][0] if director_count_result.result_set else 0
    except Exception as e:
        st.error(f"Error loading stats: {e}")
        movie_count = "Error"
        actor_count = "Error"
        director_count = "Error"
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("🎬 Movies", movie_count, help="Total movies in database")
    
    with col2:
        st.metric("👤 Actors", actor_count, help="Total actors in database")
    
    with col3:
        st.metric("🎭 Directors", director_count, help="Total directors in database")
    
    st.markdown("---")
    st.subheader("🌟 Top Rated Movies")
    
    with st.spinner("Loading top movies..."):
        top_movies = st.session_state.recommender.get_top_rated_movies(limit=5)
        
        if top_movies:
            for movie in top_movies:
                with st.container():
                    st.markdown(f"""
                    <div class="movie-card">
                        <span class="movie-title">{movie['title']}</span>
                        <span class="movie-rating">⭐ {movie['rating']}</span>
                        <br>
                        <small>Year: {movie['year']}</small>
                        <p>{movie.get('overview', '')[:200]}...</p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.warning("No movies found. Please populate the database first.")
            st.code("python scripts/populate_graph.py")

# Search Movies
elif page == "🔍 Search Movies":
    st.header("Search Movies")
    
    search_type = st.selectbox(
        "Search by:",
        ["Title", "Actor", "Director", "Genre"]
    )
    
    search_query = st.text_input(f"Enter {search_type.lower()}:")
    
    if search_query:
        with st.spinner(f"Searching for {search_query}..."):
            if search_type == "Title":
                movie = st.session_state.graph_builder.get_movie_by_title(search_query)
                if movie:
                    st.success(f"Found: {movie.get('title')}")
                    st.json(movie)
                else:
                    st.warning("Movie not found")
            
            elif search_type == "Actor":
                movies = st.session_state.graph_builder.get_actor_movies(search_query)
                if movies:
                    st.success(f"Found {len(movies)} movies")
                    for movie in movies:
                        st.write(f"- **{movie['title']}** ({movie['year']}) - ⭐ {movie['rating']}")
                else:
                    st.warning("No movies found for this actor")
            
            elif search_type == "Director":
                movies = st.session_state.recommender.recommend_by_director(search_query, limit=20)
                if movies:
                    st.success(f"Found {len(movies)} movies")
                    for movie in movies:
                        st.write(f"- **{movie['title']}** ({movie['year']}) - ⭐ {movie['rating']}")
                else:
                    st.warning("No movies found for this director")
            
            elif search_type == "Genre":
                movies = st.session_state.graph_builder.get_movies_by_genre(search_query, limit=20)
                if movies:
                    st.success(f"Found {len(movies)} {search_query} movies")
                    for movie in movies:
                        st.write(f"- **{movie['title']}** ({movie['year']}) - ⭐ {movie['rating']}")
                else:
                    st.warning("No movies found for this genre")

# Get Recommendations
elif page == "💡 Get Recommendations":
    st.header("Get Movie Recommendations")
    
    rec_type = st.selectbox(
        "Recommendation Type:",
        ["Similar Movies", "By Genre", "By Actor", "By Director", "Actor Collaboration"]
    )
    
    if rec_type == "Similar Movies":
        movie_title = st.text_input("Enter a movie title:")
        if st.button("Get Recommendations") and movie_title:
            with st.spinner("Finding similar movies..."):
                recommendations = st.session_state.recommender.recommend_similar_movies(
                    movie_title, limit=10
                )
                
                if recommendations:
                    st.success(f"Found {len(recommendations)} similar movies!")
                    for rec in recommendations:
                        with st.expander(f"{rec['title']} ({rec['year']}) - ⭐ {rec['rating']}"):
                            st.write(f"**Similarity Score:** {rec['similarity_score']}")
                            st.write(f"**Overview:** {rec.get('overview', 'N/A')}")
                else:
                    st.warning("No similar movies found")
    
    elif rec_type == "By Genre":
        genre = st.text_input("Enter genre (e.g., Action, Drama, Comedy):")
        min_rating = st.slider("Minimum rating:", 0.0, 10.0, 7.0, 0.5)
        
        if st.button("Get Recommendations") and genre:
            with st.spinner(f"Finding top {genre} movies..."):
                recommendations = st.session_state.recommender.recommend_by_genre(
                    genre, limit=10, min_rating=min_rating
                )
                
                if recommendations:
                    for rec in recommendations:
                        with st.expander(f"{rec['title']} ({rec['year']}) - ⭐ {rec['rating']}"):
                            st.write(rec.get('overview', 'N/A'))
                else:
                    st.warning("No movies found for this genre")
    
    elif rec_type == "By Actor":
        actor = st.text_input("Enter actor name:")
        if st.button("Get Recommendations") and actor:
            with st.spinner(f"Finding movies with {actor}..."):
                recommendations = st.session_state.recommender.recommend_by_actor(actor, limit=15)
                
                if recommendations:
                    for rec in recommendations:
                        st.write(f"- **{rec['title']}** ({rec['year']}) - ⭐ {rec['rating']}")
                else:
                    st.warning("No movies found for this actor")
    
    elif rec_type == "By Director":
        director = st.text_input("Enter director name:")
        if st.button("Get Recommendations") and director:
            with st.spinner(f"Finding movies by {director}..."):
                recommendations = st.session_state.recommender.recommend_by_director(director, limit=15)
                
                if recommendations:
                    for rec in recommendations:
                        st.write(f"- **{rec['title']}** ({rec['year']}) - ⭐ {rec['rating']}")
                else:
                    st.warning("No movies found for this director")
    
    elif rec_type == "Actor Collaboration":
        col1, col2 = st.columns(2)
        with col1:
            actor1 = st.text_input("First actor:")
        with col2:
            actor2 = st.text_input("Second actor:")
        
        if st.button("Find Collaborations") and actor1 and actor2:
            with st.spinner("Finding collaborations..."):
                movies = st.session_state.recommender.recommend_by_collaboration(
                    actor1, actor2, limit=10
                )
                
                if movies:
                    st.success(f"Found {len(movies)} movies where they worked together!")
                    for movie in movies:
                        st.write(f"- **{movie['title']}** ({movie['year']}) - ⭐ {movie['rating']}")
                else:
                    st.warning("No collaborations found")

# Explore Network
elif page == "🌐 Explore Network":
    st.header("Explore Actor Networks")
    
    actor_name = st.text_input("Enter actor name:")
    depth = st.slider("Degrees of separation:", 1, 3, 1)
    
    if st.button("Explore Network") and actor_name:
        with st.spinner("Building actor network..."):
            network = st.session_state.recommender.get_actor_network(actor_name, depth=depth)
            
            if network:
                st.success(f"Found {len(network)} connected actors!")
                
                for actor in network[:20]:
                    st.write(f"- **{actor['actor']}** (Connection strength: {actor['connection_strength']})")
            else:
                st.warning("No network found for this actor")

# Statistics
elif page == "📊 Statistics":
    st.header("Database Statistics")
    
    with st.spinner("Loading statistics..."):
        try:
            # Get counts
            movie_count_result = st.session_state.graph_builder.graph.query(
                "MATCH (m:Movie) RETURN count(m) as count"
            )
            actor_count_result = st.session_state.graph_builder.graph.query(
                "MATCH (a:Actor) RETURN count(a) as count"
            )
            director_count_result = st.session_state.graph_builder.graph.query(
                "MATCH (d:Director) RETURN count(d) as count"
            )
            genre_count_result = st.session_state.graph_builder.graph.query(
                "MATCH (g:Genre) RETURN count(g) as count"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("🎬 Movies", movie_count_result.result_set[0][0] if movie_count_result.result_set else 0)
                st.metric("👤 Actors", actor_count_result.result_set[0][0] if actor_count_result.result_set else 0)
            
            with col2:
                st.metric("🎭 Directors", director_count_result.result_set[0][0] if director_count_result.result_set else 0)
                st.metric("🎪 Genres", genre_count_result.result_set[0][0] if genre_count_result.result_set else 0)
            
            st.markdown("---")
            st.subheader("Top Genres")
            
            # Get genre distribution
            genre_result = st.session_state.graph_builder.graph.query("""
                MATCH (m:Movie)-[:HAS_GENRE]->(g:Genre)
                RETURN g.name as genre, count(m) as movie_count
                ORDER BY movie_count DESC
                LIMIT 10
            """)
            
            if genre_result.result_set:
                import pandas as pd
                df = pd.DataFrame(genre_result.result_set, columns=['Genre', 'Movie Count'])
                st.bar_chart(df.set_index('Genre'))
            
        except Exception as e:
            st.error(f"Error loading statistics: {e}")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center'>
    <p>Built with ❤️ using FalkorDB, spaCy, and Streamlit</p>
</div>
""", unsafe_allow_html=True)