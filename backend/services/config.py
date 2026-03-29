import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 100
    TOP_K = 5

    # Dynamic RAG Configuration
    ENABLE_DYNAMIC_RAG = os.getenv("ENABLE_DYNAMIC_RAG", "true").lower() == "true"
    MIN_CONFIDENCE_THRESHOLD = float(os.getenv("MIN_CONFIDENCE_THRESHOLD", "0.7"))
    MIN_RESULTS_THRESHOLD = int(os.getenv("MIN_RESULTS_THRESHOLD", "1"))
    MAX_EXTERNAL_FETCH = int(os.getenv("MAX_EXTERNAL_FETCH", "3"))

    # Supabase
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")

config = Config()
