import os
import chromadb
from pathlib import Path
from sqlalchemy import create_engine, text
from langchain_core.tools import tool
from sentence_transformers import SentenceTransformer

# ==========================================================================
# PATH & DATABASE CONFIGURATION
# ==========================================================================
SCRIPT_DIR = Path(__file__).resolve().parent       # backend-service/agents
BACKEND_DIR = SCRIPT_DIR.parent                   # backend-service
ROOT_DIR = BACKEND_DIR.parent                     # Root folder

DB_PATH = ROOT_DIR / "vector_db"
MODELS_DIR = ROOT_DIR / "local_models"

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("CRITICAL: DATABASE_URL is not set in the environment variables.")

db_engine = create_engine(DATABASE_URL)

# Load local bi-encoder embedding model for ChromaDB lookup
local_bi_path = MODELS_DIR / "all-MiniLM-L6-v2"
embedding_model = SentenceTransformer(str(local_bi_path)) if local_bi_path.is_dir() else SentenceTransformer('all-MiniLM-L6-v2')


# ==========================================================================
# SPECIALIZED AGENT TOOLS
# ==========================================================================

@tool
def agent_sql_tool(sql_query: str) -> str:
    """
    Executes a PostgreSQL query to fetch structured data (CSV/Database records).
    Use this for querying tables/views like 'employees_view' or 'cleaned_csv_records'.
    """
    print(f"[TOOL - SQL] Executing Query: {sql_query}")
    try:
        with db_engine.connect() as conn:
            result = conn.execute(text(sql_query))
            rows = result.fetchall()
            keys = result.keys()
            
            if not rows:
                return "No matching database records found."
            
            # Format output as readable dict string list
            formatted_results = [dict(zip(keys, row)) for row in rows]
            return str(formatted_results[:15])  # Cap at 15 records to fit context window
            
    except Exception as e:
        print(f"[TOOL - SQL ERROR]: {str(e)}")
        return f"Database query execution failed: {str(e)}"


@tool
def agent_retrieval_tool(search_term: str) -> str:
    """
    Queries ChromaDB vector database to retrieve context from English PDF documents, 
    policies, and technical diagnostic files.
    """
    print(f"[TOOL - CHROMA] Querying vector DB for: '{search_term}'")
    try:
        chroma_client = chromadb.PersistentClient(path=str(DB_PATH))
        collection = chroma_client.get_collection(name="pdf_documents")
        
        # Generate query embedding
        query_emb = embedding_model.encode([search_term]).tolist()
        
        # Fetch top 3 semantic document matches
        results = collection.query(query_embeddings=query_emb, n_results=3)
        
        docs = results.get("documents", [[]])[0]
        if not docs:
            return "No matching policy documents found in ChromaDB."
            
        return "\n---\n".join(docs)
        
    except Exception as e:
        print(f"[TOOL - CHROMA ERROR]: {str(e)}")
        return f"ChromaDB search failed: {str(e)}"


agent_tools_list = [agent_sql_tool, agent_retrieval_tool]