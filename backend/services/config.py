import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen/qwen3.8-27b")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    SPEECH_TO_TEXT_MODEL = os.getenv("SPEECH_TO_TEXT_MODEL", "whisper-large-v3-turbo")
    MAX_VOICE_INPUT_BYTES = int(os.getenv("MAX_VOICE_INPUT_BYTES", str(25 * 1024 * 1024)))
    MAX_DOCUMENT_UPLOAD_BYTES = int(os.getenv("MAX_DOCUMENT_UPLOAD_BYTES", str(10 * 1024 * 1024)))
    MAX_DOCUMENT_EXTRACTED_CHARS = int(os.getenv("MAX_DOCUMENT_EXTRACTED_CHARS", "250000"))
    MAX_UPLOADED_DOCUMENTS_PER_USER = int(os.getenv("MAX_UPLOADED_DOCUMENTS_PER_USER", "8"))
    # User research is intentionally separate from the shared Chroma legal corpus.
    WORKSPACE_DB_PATH = os.getenv("WORKSPACE_DB_PATH", "./workspace_data/autocase_workspace.db")
    MAX_WORKSPACE_ITEMS_PER_USER = int(os.getenv("MAX_WORKSPACE_ITEMS_PER_USER", "250"))
    MAX_WORKSPACE_CONTENT_CHARS = int(os.getenv("MAX_WORKSPACE_CONTENT_CHARS", "250000"))
    CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 100
    TOP_K = 5
    RETRIEVAL_CANDIDATE_MULTIPLIER = int(os.getenv("RETRIEVAL_CANDIDATE_MULTIPLIER", "3"))
    MAX_CHUNKS_PER_SOURCE = int(os.getenv("MAX_CHUNKS_PER_SOURCE", "2"))

    # Dynamic RAG Configuration
    ENABLE_DYNAMIC_RAG = os.getenv("ENABLE_DYNAMIC_RAG", "true").lower() == "true"
    MIN_CONFIDENCE_THRESHOLD = float(os.getenv("MIN_CONFIDENCE_THRESHOLD", "0.7"))
    MIN_RESULTS_THRESHOLD = int(os.getenv("MIN_RESULTS_THRESHOLD", "1"))
    MAX_EXTERNAL_FETCH = int(os.getenv("MAX_EXTERNAL_FETCH", "3"))

    # Supabase
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")

config = Config()
