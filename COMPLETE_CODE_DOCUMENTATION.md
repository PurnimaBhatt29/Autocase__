# AutoCase — Complete Code Documentation

> Senior Software Engineer & Technical Documentation
> Every file, every line, every keyword explained in detail.

---

## Table of Contents

1. Project Overview
2. Backend Files
   - backend/.env
   - backend/main.py
   - backend/models/schemas.py
   - backend/services/config.py
   - backend/services/auth.py
   - backend/services/llm_service.py
   - backend/services/rag_service.py
   - backend/services/document_export.py
   - backend/api/routes.py
   - backend/rag/embeddings/embedding_service.py
   - backend/rag/retrieval/vector_store.py
   - backend/rag/ingestion/document_processor.py
   - backend/rag/prompts/prompt_templates.py
   - backend/scrapers/indian_kanoon_scraper.py
   - backend/scrapers/bareacts_scraper.py
3. Frontend Files
   - frontend/.env
   - frontend/src/services/supabase.js
   - frontend/src/services/api.js
   - frontend/src/App.jsx
   - frontend/src/pages/Login.jsx
   - frontend/src/pages/Signup.jsx
   - frontend/src/pages/Search.jsx
   - frontend/src/pages/Compare.jsx
   - frontend/src/pages/Chat.jsx
   - frontend/src/pages/Acts.jsx
   - frontend/src/components/Navbar.jsx
   - frontend/src/components/Card.jsx
   - frontend/src/components/Button.jsx
   - frontend/src/components/Input.jsx
4. Final Architecture Summary

---

## 1. Project Overview

AutoCase is a full-stack AI-powered Indian legal research platform. It allows users to:
- Search for legal cases and constitutional articles
- Compare two legal cases side by side
- Generate structured case briefs
- Chat with an AI legal assistant
- Export results as Word documents

The system uses a technique called **RAG (Retrieval-Augmented Generation)**. Instead of asking an AI to answer from memory (which causes hallucinations), it first retrieves real legal documents, then passes them to the AI as context. The AI then generates answers grounded in actual legal text.

---

## 2. Backend Files

---

### FILE: `backend/.env`

**Purpose:** Stores all secret keys and configuration values. This file is never committed to Git. It is read by Python at startup using the `dotenv` library.

**Why it exists:** Hardcoding API keys in source code is a security risk. `.env` keeps secrets separate from code.

**Line-by-line explanation:**

```
GROQ_API_KEY=gsk_...
```
The API key for Groq cloud service. Groq runs the LLM (Large Language Model). Without this, the AI cannot generate responses. The key starts with `gsk_`.

```
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```
The name of the model used to convert text into numbers (vectors). `all-MiniLM-L6-v2` is a lightweight model that runs locally on your machine. It converts sentences into 384-dimensional float arrays.

```
LLM_MODEL=llama-3.3-70b-versatile
```
The specific Groq model to use for generating text responses. `llama-3.3-70b-versatile` means LLaMA version 3.3, 70 billion parameters, versatile variant. Larger parameter count = smarter but slower.

```
CHROMA_PERSIST_DIR=./chroma_db
```
The folder path where ChromaDB saves its data. `./` means relative to the backend folder. Data is saved here so it survives server restarts.

```
GEMINI_API_KEY=AIza...
```
API key for Google Gemini. Used as fallback if Groq fails.

```
GEMINI_MODEL=gemini-2.0-flash
```
The specific Gemini model. `flash` = faster, cheaper variant.

```
ENABLE_DYNAMIC_RAG=true
```
Boolean flag. When `true`, the system will automatically scrape Indian Kanoon when local database has insufficient results.

```
MIN_CONFIDENCE_THRESHOLD=0.7
```
ChromaDB returns cosine distance scores. Lower distance = more similar. If the best match has distance > 0.7, it means the local database doesn't have relevant content, so web scraping is triggered.

```
MIN_RESULTS_THRESHOLD=1
```
If fewer than 1 result is found in ChromaDB, trigger web scraping.

```
MAX_EXTERNAL_FETCH=3
```
Maximum number of cases to fetch from Indian Kanoon per query.

```
SUPABASE_URL=https://...supabase.co
```
The URL of your Supabase project. Used by the frontend to connect to Supabase auth.

```
SUPABASE_JWT_SECRET=...
```
The secret key used to verify JWT tokens issued by Supabase. Used by the backend to validate that requests come from authenticated users.

---

### FILE: `backend/main.py`

**Purpose:** The entry point of the entire backend application. Creates the FastAPI app, configures middleware, registers routes, and starts the server.

**Why it exists:** Every web application needs a single starting point. This file is what you run with `python main.py`.

**Line-by-line explanation:**

```python
from fastapi import FastAPI
```
Imports the `FastAPI` class from the `fastapi` library. FastAPI is a modern Python web framework for building REST APIs. If removed, the entire backend cannot start.

```python
from fastapi.middleware.cors import CORSMiddleware
```
Imports `CORSMiddleware`. CORS = Cross-Origin Resource Sharing. Browsers block requests from one domain (localhost:3000) to another (localhost:8000) by default. This middleware disables that restriction. Without it, the React frontend cannot call the backend.

```python
from api.routes import router
```
Imports the `router` object from `api/routes.py`. The router contains all the API endpoint definitions (like `/legal-query`, `/chat`, etc.).

```python
import uvicorn
```
Imports `uvicorn`, an ASGI server. ASGI = Asynchronous Server Gateway Interface. It is the program that actually listens on port 8000 and handles HTTP connections.

```python
import logging
```
Python's built-in logging module. Used to print structured log messages with timestamps and severity levels (INFO, WARNING, ERROR).

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```
Configures the logging system globally. `level=logging.INFO` means show INFO and above (INFO, WARNING, ERROR, CRITICAL). The format string defines how each log line looks: timestamp - module name - level - message.

```python
app = FastAPI(
    title="AutoCase Legal Research API",
    description="AI-powered legal research platform with Dynamic RAG",
    version="2.0.0"
)
```
Creates the FastAPI application instance. `title`, `description`, `version` appear in the auto-generated API documentation at `http://localhost:8000/docs`.

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```
Adds CORS middleware to the app. `allow_origins=["*"]` means accept requests from any domain. `allow_methods=["*"]` means accept GET, POST, PUT, DELETE, etc. In production, you would restrict `allow_origins` to your specific frontend domain.

```python
app.include_router(router, prefix="/api/v1", tags=["legal"])
```
Registers all routes from `routes.py` under the prefix `/api/v1`. So a route defined as `/legal-query` becomes `/api/v1/legal-query`. `tags=["legal"]` groups them in the API docs.

```python
@app.get("/")
async def root():
    return {
        "message": "AutoCase Legal Research API",
        "version": "1.0.0",
        "docs": "/docs"
    }
```
Defines a simple GET endpoint at the root URL `/`. Returns a JSON object. `async def` means this is an asynchronous function — it can handle multiple requests concurrently without blocking.

```python
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
```
`if __name__ == "__main__"` means: only run this block if the file is executed directly (not imported). `uvicorn.run("main:app", ...)` starts the server. `"main:app"` means "find the `app` variable in the `main` module". `host="0.0.0.0"` means accept connections from any network interface. `port=8000` is the port number. `reload=True` means auto-restart when code changes (development mode).

---

### FILE: `backend/models/schemas.py`

**Purpose:** Defines the shape (structure) of all data going in and out of the API. Uses Pydantic for automatic validation.

**Why it exists:** Without schemas, the API would accept any random JSON. Pydantic validates that required fields exist and have the correct types, returning clear error messages if not.

**Imports:**

```python
from pydantic import BaseModel
```
`BaseModel` is the base class for all Pydantic models. Every schema class inherits from it. Pydantic automatically validates data and converts types.

```python
from typing import Optional, List
```
`Optional` means a field can be `None` or its specified type. `List` means a list of items of a specified type. These are Python type hints.

**Classes:**

```python
class LegalQuery(BaseModel):
    query: str
    top_k: Optional[int] = 5
```
Used for the `/legal-query` endpoint. `query: str` means the request body must have a `query` field that is a string. `top_k: Optional[int] = 5` means `top_k` is optional; if not provided, it defaults to 5. `top_k` controls how many results to retrieve from ChromaDB.

```python
class CaseBriefRequest(BaseModel):
    case_name: str
```
Used for `/case-brief` and `/export/docx`. Requires a `case_name` string.

```python
class CompareCasesRequest(BaseModel):
    case1: str
    case2: str
```
Used for `/compare-cases`. Requires two case name strings.

```python
class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[dict]] = []
```
Used for `/chat`. `message` is the current user message. `conversation_history` is a list of previous messages (each a dict with `role` and `content`). Defaults to empty list.

```python
class LegalResponse(BaseModel):
    answer: str
    sources: List[dict]
    metadata: Optional[dict] = None
```
The standard response format for all endpoints. `answer` is the AI-generated text. `sources` is a list of source documents used. `metadata` is optional extra info.

---

### FILE: `backend/services/config.py`

**Purpose:** Reads all environment variables from `.env` and exposes them as a single `config` object used throughout the backend.

**Why it exists:** Centralizes all configuration. Instead of calling `os.getenv()` in every file, all files import `config` and access `config.GROQ_API_KEY`, etc.

**Line-by-line:**

```python
import os
```
Python's built-in module for interacting with the operating system. `os.getenv()` reads environment variables.

```python
from dotenv import load_dotenv
```
Imports `load_dotenv` from the `python-dotenv` library. This function reads the `.env` file and loads all key=value pairs into the process's environment variables.

```python
load_dotenv()
```
Actually executes the loading. Must be called before any `os.getenv()` calls. After this line, all variables from `.env` are available via `os.getenv()`.

```python
class Config:
```
A plain Python class (not inheriting from anything). Acts as a namespace to group all config values together.

```python
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
```
Reads the `GROQ_API_KEY` variable from the environment. If not set, returns `None`. Class-level variable (not instance variable).

```python
    LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
```
Reads `LLM_MODEL`. The second argument `"llama-3.3-70b-versatile"` is the default value used if the variable is not set in `.env`.

```python
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 100
```
Hardcoded constants (not from `.env`). `CHUNK_SIZE=800` means split documents into chunks of 800 words. `CHUNK_OVERLAP=100` means consecutive chunks share 100 words to preserve context at boundaries.

```python
    ENABLE_DYNAMIC_RAG = os.getenv("ENABLE_DYNAMIC_RAG", "true").lower() == "true"
```
Reads the string `"true"` or `"false"` from `.env`, converts to lowercase, and compares to `"true"`. Result is a Python boolean `True` or `False`.

```python
    MIN_CONFIDENCE_THRESHOLD = float(os.getenv("MIN_CONFIDENCE_THRESHOLD", "0.7"))
```
Reads as string, converts to float. `float()` is needed because `os.getenv()` always returns strings.

```python
    MIN_RESULTS_THRESHOLD = int(os.getenv("MIN_RESULTS_THRESHOLD", "1"))
```
Same pattern but converts to integer.

```python
config = Config()
```
Creates a single instance of the Config class. All other files import this instance: `from services.config import config`.

---

### FILE: `backend/services/auth.py`

**Purpose:** Provides the `verify_token` function used as a dependency in API routes to authenticate requests.

**Why it exists:** Protects API endpoints so only authenticated users can access them.

**Line-by-line:**

```python
import logging
```
Standard Python logging module.

```python
from fastapi import Depends
```
`Depends` is FastAPI's dependency injection system. When you write `user=Depends(verify_token)` in a route, FastAPI automatically calls `verify_token` before the route handler runs.

```python
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
```
`HTTPBearer` is a FastAPI security scheme that extracts Bearer tokens from the `Authorization` header. `HTTPAuthorizationCredentials` is the object it returns, containing the token string.

```python
logger = logging.getLogger(__name__)
```
Creates a logger named after the current module (`services.auth`). Log messages from this file will show `services.auth` as the source.

```python
security = HTTPBearer(auto_error=False)
```
Creates an HTTPBearer instance. `auto_error=False` means if no Authorization header is present, don't automatically return a 401 error — instead pass `None` to the function. This allows the function to handle missing credentials gracefully.

```python
def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
```
Defines the `verify_token` function. `credentials` is automatically populated by FastAPI using the `security` dependency. The type hint `HTTPAuthorizationCredentials` tells FastAPI what type to expect.

```python
    return {"sub": "user", "email": "user@autocase.local"}
```
Currently returns a dummy user dict without actually verifying anything. This is because Supabase handles auth on the frontend. The `sub` field is the user ID, `email` is the user's email. Routes receive this dict as the `user` parameter.

---

### FILE: `backend/services/llm_service.py`

**Purpose:** Wraps the Groq and Gemini APIs into a single service. Implements automatic fallback from Groq to Gemini if Groq fails.

**Why it exists:** Centralizes all LLM communication. The rest of the app calls `llm_service.generate_response()` without knowing which AI provider is being used.

**Line-by-line:**

```python
import logging
```
Standard logging.

```python
from groq import Groq
```
Imports the `Groq` client class from the `groq` Python library. This library handles HTTP communication with the Groq API.

```python
from services.config import config
```
Imports the config singleton to access API keys and model names.

```python
logger = logging.getLogger(__name__)
```
Module-level logger.

```python
class LLMService:
```
A class that encapsulates all LLM functionality.

```python
    def __init__(self):
```
Constructor — runs when `LLMService()` is called.

```python
        self.groq_client = Groq(api_key=config.GROQ_API_KEY) if config.GROQ_API_KEY else None
```
Creates a Groq client only if `GROQ_API_KEY` is set. The ternary `X if condition else Y` means: use X if condition is true, else use Y. If no key, `groq_client` is `None`.

```python
        self.groq_model = config.LLM_MODEL
```
Stores the model name string (e.g., `"llama-3.3-70b-versatile"`).

```python
        self.gemini_client = None
        if config.GEMINI_API_KEY:
            try:
                from google import genai
                self.gemini_client = genai.Client(api_key=config.GEMINI_API_KEY)
                self.gemini_model = config.GEMINI_MODEL
            except ImportError:
                logger.warning("google-genai not installed.")
```
Tries to initialize Gemini. The import is inside `__init__` (lazy import) so the app doesn't crash if `google-genai` is not installed. `ImportError` is caught if the package is missing.

```python
    def generate_response(self, prompt: str, system_message: str = None) -> str:
```
Main method. Takes a `prompt` (user message) and optional `system_message` (instructions for the AI). Returns a string response.

```python
        if self.groq_client:
            try:
                messages = []
                if system_message:
                    messages.append({"role": "system", "content": system_message})
                messages.append({"role": "user", "content": prompt})
```
Builds the messages list. Groq uses OpenAI-compatible chat format: a list of dicts with `role` and `content`. `system` role sets AI behavior. `user` role is the actual query.

```python
                response = self.groq_client.chat.completions.create(
                    model=self.groq_model,
                    messages=messages,
                    temperature=0.3,
                    max_tokens=2048
                )
```
Calls the Groq API. `temperature=0.3` controls randomness — 0 = deterministic, 1 = very random. 0.3 is low, meaning factual and consistent responses. `max_tokens=2048` limits response length.

```python
                return response.choices[0].message.content
```
Extracts the text from the response. `choices[0]` is the first (and usually only) completion. `.message.content` is the actual text string.

```python
            except Exception as e:
                logger.warning(f"Groq failed: {e}. Trying Gemini fallback...")
```
If anything goes wrong with Groq (network error, rate limit, model error), catch the exception and fall through to Gemini.

```python
        if self.gemini_client:
            try:
                full_prompt = f"{system_message}\n\n{prompt}" if system_message else prompt
                response = self.gemini_client.models.generate_content(
                    model=self.gemini_model,
                    contents=full_prompt
                )
                return response.text
```
Gemini doesn't use the same message format as Groq. It takes a single string. So system message and prompt are concatenated with double newline.

```python
    def generate_with_context(self, query: str, context: str, prompt_template: str) -> str:
        prompt = prompt_template.format(context=context, query=query)
        return self.generate_response(prompt)
```
Helper method. Takes a prompt template string with `{context}` and `{query}` placeholders, fills them in using `.format()`, then calls `generate_response()`.

```python
llm_service = LLMService()
```
Creates a single global instance. All other files import this: `from services.llm_service import llm_service`.

---

### FILE: `backend/services/rag_service.py`

**Purpose:** The brain of the entire application. Orchestrates the full RAG pipeline: embedding generation, vector search, web scraping, knowledge base expansion, and LLM response generation.

**Why it exists:** Separates the complex RAG logic from the API routes. Routes just call `rag_service.legal_query()` without knowing the internals.

**Imports:**

```python
from rag.embeddings.embedding_service import embedding_service
```
Imports the embedding service singleton to convert text to vectors.

```python
from rag.retrieval.vector_store import vector_store
```
Imports the ChromaDB wrapper to search and store documents.

```python
from services.llm_service import llm_service
```
Imports the LLM service to generate AI responses.

```python
from services.config import config
```
Imports configuration values.

```python
from rag.prompts.prompt_templates import *
```
Imports ALL prompt template strings (`LEGAL_QUERY_PROMPT`, `CASE_BRIEF_PROMPT`, etc.). The `*` means import everything.

```python
from scrapers.indian_kanoon_scraper import scraper as ik_scraper
```
Imports the Indian Kanoon scraper, aliased as `ik_scraper` to avoid name conflicts.

```python
from scrapers.bareacts_scraper import bareacts_scraper
```
Imports the BareActs scraper.

```python
from rag.ingestion.document_processor import document_processor
```
Imports the document processor for cleaning and chunking text.

```python
from typing import List, Dict
```
Type hints for function signatures.

**Class: `RAGService`**

```python
def __init__(self):
    self.enable_dynamic_rag = config.ENABLE_DYNAMIC_RAG
    self.min_confidence_threshold = config.MIN_CONFIDENCE_THRESHOLD
    self.min_results_threshold = config.MIN_RESULTS_THRESHOLD
    self.max_external_fetch = config.MAX_EXTERNAL_FETCH
```
Stores config values as instance attributes for easy access throughout the class.

**Method: `retrieve_context(query, top_k=5)`**

This is the core Dynamic RAG method.

```python
query_embedding = embedding_service.generate_embedding(query)
```
Converts the user's text query into a 384-dimensional vector. This vector represents the semantic meaning of the query.

```python
results = vector_store.search(query_embedding, top_k)
```
Searches ChromaDB for the `top_k` most similar vectors. Returns documents, metadata, and distance scores.

```python
documents = results["documents"][0] if results["documents"] else []
metadatas = results["metadatas"][0] if results["metadatas"] else []
distances = results["distances"][0] if results.get("distances") else []
```
Extracts the nested lists from ChromaDB's response format. ChromaDB returns results as `[[item1, item2, ...]]` (list of lists), so `[0]` gets the inner list.

```python
needs_web_fetch = (
    len(documents) < self.min_results_threshold
    or not distances
    or (distances and min(distances) > self.min_confidence_threshold)
)
```
Decides whether to trigger web scraping. Three conditions trigger it:
1. Fewer documents than threshold (not enough results)
2. No distance scores returned (empty DB)
3. Best match distance is too high (results are not relevant enough)

```python
if self.enable_dynamic_rag and needs_web_fetch:
    new_docs, new_metas = self._fetch_external_data(query)
    if new_docs:
        self._expand_knowledge_base(new_docs, new_metas)
        documents = new_docs + documents
        metadatas = new_metas + metadatas
```
If web fetch is needed: fetch from Indian Kanoon and BareActs, store in ChromaDB, prepend to existing results (fresh docs first).

```python
context = "\n\n---\n\n".join(documents[:top_k])
```
Joins the top documents into a single context string, separated by `---` dividers. This string is passed to the LLM.

**Method: `_fetch_external_data(query)`**

Fetches from both Indian Kanoon and BareActs Live.

```python
cases = ik_scraper.search_cases(query, max_results=self.max_external_fetch + 1)
for case in cases[:self.max_external_fetch]:
    case_details = ik_scraper.get_case_details(case["url"])
    if case_details.get("judgement") and len(case_details["judgement"]) > 100:
        chunks = document_processor.process_document(case_details["judgement"], metadata)
        for chunk in chunks[:3]:
            all_documents.append(chunk["text"])
            all_metadatas.append(chunk["metadata"])
```
For each case found: fetch its full judgment text, process into chunks, take first 3 chunks (to avoid too much data), add to results list.

**Method: `_expand_knowledge_base(documents, metadatas)`**

```python
embeddings = embedding_service.generate_embeddings_batch(documents)
vector_store.add_documents(embeddings=embeddings, documents=documents, metadatas=metadatas)
```
Generates embeddings for all new documents in one batch call (more efficient than one at a time), then stores them in ChromaDB.

**Method: `legal_query(query)`**

```python
if not context.strip():
    fallback_prompt = "You are an expert Indian legal assistant..."
    answer = llm_service.generate_response(fallback_prompt)
    return {"answer": answer, "sources": []}
```
If both ChromaDB and web scraping return nothing, falls back to asking the LLM directly from its training knowledge (no RAG context).

**Method: `compare_cases(case1, case2)`**

```python
context1, sources1 = self.retrieve_context(case1, top_k=3)
context2, sources2 = self.retrieve_context(case2, top_k=3)
prompt = CASE_COMPARISON_PROMPT.format(
    case1_name=case1, case2_name=case2,
    context1=context1, context2=context2
)
```
Retrieves context for each case separately, then combines them into a single comparison prompt.

---

### FILE: `backend/services/document_export.py`

**Purpose:** Converts AI-generated text into downloadable Word (.docx) and PDF files.

**Why it exists:** Users need to save and share legal research. This file handles file creation.

**Line-by-line:**

```python
from docx import Document
```
Imports `Document` from `python-docx` library. `Document()` creates a new blank Word document object.

```python
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
```
`letter` is the standard US letter page size (8.5 x 11 inches) as a tuple `(612, 792)` in points. `canvas` is ReportLab's drawing surface for PDFs.

```python
import os
```
Used for `os.makedirs()` to create the exports folder.

**Function: `export_to_docx(content, title)`**

```python
doc = Document()
```
Creates a new empty Word document in memory.

```python
doc.add_heading(title, 0)
```
Adds a heading. Level `0` is the largest heading (Title style in Word).

```python
for paragraph in content.split('\n\n'):
    if paragraph.strip():
        doc.add_paragraph(paragraph.strip())
```
Splits the AI response by double newlines (paragraph breaks). Each block becomes a separate Word paragraph. `strip()` removes leading/trailing whitespace.

```python
filename = f"exports/{title.replace(' ', '_')}.docx"
os.makedirs('exports', exist_ok=True)
doc.save(filename)
return filename
```
Creates the `exports/` folder if it doesn't exist (`exist_ok=True` prevents error if folder already exists). Saves the document. Returns the file path so the route can send it.

**Function: `export_to_pdf(content, title)`**

```python
c = canvas.Canvas(filename, pagesize=letter)
c.setFont("Helvetica-Bold", 16)
c.drawString(50, 750, title)
```
Creates a PDF canvas. Sets font to Helvetica Bold size 16. Draws the title at coordinates (50, 750) — x=50 from left, y=750 from bottom (PDF coordinates start from bottom-left).

```python
y_position = 720
for line in content.split('\n'):
    if y_position < 50:
        c.showPage()
        y_position = 750
    c.drawString(50, y_position, line[:80])
    y_position -= 15
```
Draws each line of text. `y_position -= 15` moves down 15 points for each line. When `y_position < 50` (near bottom of page), `c.showPage()` starts a new page and resets position.

---

### FILE: `backend/api/routes.py`

**Purpose:** Defines all REST API endpoints. Each function handles one HTTP request type.

**Why it exists:** Separates routing logic from business logic. Routes just receive requests, call services, and return responses.

**Imports:**

```python
from fastapi import APIRouter, HTTPException, Depends
```
`APIRouter` groups related routes. `HTTPException` raises HTTP error responses. `Depends` injects dependencies (like `verify_token`).

```python
from models.schemas import *
```
Imports all Pydantic schema classes for request/response validation.

```python
from services.rag_service import rag_service
```
The RAG service that does all the AI work.

```python
from services.auth import verify_token
```
The authentication dependency function.

```python
from fastapi.responses import FileResponse
```
Special response type for sending files (used for DOCX download).

```python
router = APIRouter()
```
Creates a router instance. Routes are registered on this object, then mounted in `main.py`.

**Each endpoint follows the same pattern:**

```python
@router.post("/legal-query", response_model=LegalResponse)
async def legal_query(request: LegalQuery, user=Depends(verify_token)):
    try:
        result = rag_service.legal_query(request.query)
        return LegalResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

- `@router.post("/legal-query")` — registers this function as a POST handler for `/legal-query`
- `response_model=LegalResponse` — FastAPI validates and serializes the response using this schema
- `request: LegalQuery` — FastAPI automatically parses the JSON body into a `LegalQuery` object
- `user=Depends(verify_token)` — FastAPI calls `verify_token` first; if it raises an exception, the route never runs
- `LegalResponse(**result)` — `**result` unpacks the dict `{"answer": ..., "sources": ...}` as keyword arguments
- `HTTPException(status_code=500)` — returns a 500 Internal Server Error if anything goes wrong

```python
@router.post("/export/docx")
async def export_docx(request: CaseBriefRequest, user=Depends(verify_token)):
    result = rag_service.generate_case_brief(request.case_name)
    filename = export_to_docx(result['answer'], request.case_name)
    return FileResponse(filename, filename=f"{request.case_name}.docx")
```
`FileResponse` reads the file from disk and streams it to the client as a binary download. The browser receives it as a file attachment.

```python
@router.get("/health")
async def health_check():
    return {"status": "healthy"}
```
Simple health check endpoint. No auth required. Used to verify the server is running.

---

### FILE: `backend/rag/embeddings/embedding_service.py`

**Purpose:** Converts text strings into numerical vectors (embeddings) using a local AI model.

**Why it exists:** Vector similarity search requires numbers, not text. This service is the bridge between text and vectors.

**Line-by-line:**

```python
from sentence_transformers import SentenceTransformer
```
Imports `SentenceTransformer` from the `sentence-transformers` library. This library provides pre-trained models that convert sentences to vectors. The model runs locally — no API call needed.

```python
from services.config import config
```
Imports config to get the model name.

```python
class EmbeddingService:
    def __init__(self):
        self.model = SentenceTransformer(config.EMBEDDING_MODEL)
```
Downloads and loads the model on first run. `config.EMBEDDING_MODEL` is `"sentence-transformers/all-MiniLM-L6-v2"`. The model is cached locally after first download.

```python
    def generate_embedding(self, text: str):
        return self.model.encode(text).tolist()
```
`self.model.encode(text)` returns a NumPy array of 384 floats. `.tolist()` converts it to a Python list, which is JSON-serializable and compatible with ChromaDB.

```python
    def generate_embeddings_batch(self, texts: list):
        return self.model.encode(texts).tolist()
```
Encodes multiple texts at once. More efficient than calling `generate_embedding` in a loop because the model processes them in parallel on GPU/CPU.

```python
embedding_service = EmbeddingService()
```
Singleton instance. Model is loaded once at startup.

---

### FILE: `backend/rag/retrieval/vector_store.py`

**Purpose:** Wraps ChromaDB to provide simple `add_documents` and `search` methods with deduplication and error handling.

**Why it exists:** ChromaDB's raw API is verbose. This wrapper simplifies it and adds safety checks.

**Imports:**

```python
import chromadb
```
The ChromaDB client library.

```python
import uuid
```
Python's built-in UUID generator. Used to create unique IDs for each document stored in ChromaDB.

**Class: `VectorStore`**

```python
self.client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
```
`PersistentClient` saves data to disk at the specified path. Unlike `EphemeralClient` (in-memory only), data survives server restarts.

```python
self.collection = self.client.get_or_create_collection(
    name="legal_documents",
    metadata={"hnsw:space": "cosine"}
)
```
Gets existing collection or creates new one named `"legal_documents"`. `hnsw:space: "cosine"` sets the distance metric to cosine similarity. HNSW = Hierarchical Navigable Small World, the algorithm used for fast approximate nearest neighbor search.

**Method: `add_documents(embeddings, documents, metadatas)`**

```python
for emb, doc, meta in zip(embeddings, documents, metadatas):
    if not self.document_exists(doc):
        new_embeddings.append(emb)
        ...
        new_ids.append(str(uuid.uuid4()))
```
`zip()` iterates three lists simultaneously. For each document, checks if it already exists (deduplication). `uuid.uuid4()` generates a random unique ID like `"550e8400-e29b-41d4-a716-446655440000"`.

```python
self.collection.add(
    embeddings=new_embeddings,
    documents=new_documents,
    metadatas=new_metadatas,
    ids=new_ids
)
```
Stores documents in ChromaDB. Each document needs: its embedding vector, the original text, metadata dict, and a unique ID.

**Method: `search(query_embedding, top_k=5)`**

```python
count = self.collection.count()
if count == 0:
    return {"documents": [[]], "metadatas": [[]], "distances": [[]]}
```
Safety check — ChromaDB throws an error if you query an empty collection. Returns empty results instead.

```python
safe_k = min(top_k, count)
```
Can't request more results than documents exist. `min()` prevents this error.

```python
results = self.collection.query(
    query_embeddings=[query_embedding],
    n_results=safe_k,
    include=["documents", "metadatas", "distances"]
)
```
Performs the vector similarity search. `query_embeddings` is wrapped in a list because ChromaDB supports batch queries. `include` specifies what to return.

**Method: `document_exists(text)`**

```python
snippet = text[:200].strip()
existing = self.collection.get(where_document={"$contains": snippet[:80]})
return len(existing["documents"]) > 0
```
Checks if a document with similar content exists by searching for the first 80 characters. `$contains` is ChromaDB's text search operator. Returns `True` if found.

---

### FILE: `backend/rag/ingestion/document_processor.py`

**Purpose:** Cleans raw text and splits it into smaller chunks suitable for embedding and storage.

**Why it exists:** LLMs have token limits. Long documents must be split. Overlapping chunks preserve context at boundaries.

**Imports:**

```python
import re
```
Python's built-in regular expression module. Used for text cleaning patterns.

```python
from typing import List, Dict
```
Type hints.

**Method: `clean_text(text)`**

```python
text = re.sub(r'<[^>]+>', '', text)
```
Removes HTML tags. `r'<[^>]+>'` is a regex pattern: `<` matches opening bracket, `[^>]+` matches one or more characters that are not `>`, `>` matches closing bracket. Replaces with empty string `''`.

```python
text = re.sub(r'\s+', ' ', text)
```
Replaces multiple whitespace characters (spaces, tabs, newlines) with a single space. `\s+` matches one or more whitespace characters.

```python
text = re.sub(r'\n+', '\n', text)
```
Replaces multiple consecutive newlines with a single newline.

```python
return text.strip()
```
Removes leading and trailing whitespace from the entire string.

**Method: `chunk_text(text, chunk_size, overlap)`**

```python
words = text.split()
```
Splits text into a list of words by whitespace.

```python
for i in range(0, len(words), chunk_size - overlap):
    chunk = ' '.join(words[i:i + chunk_size])
```
`range(0, len(words), chunk_size - overlap)` generates start indices: 0, 700, 1400, ... (with chunk_size=800, overlap=100, step=700). `words[i:i + chunk_size]` slices 800 words. `' '.join(...)` rejoins them into a string.

The overlap means chunk 1 ends at word 800, chunk 2 starts at word 700 — they share 100 words. This ensures a sentence split across a boundary is still fully represented in at least one chunk.

**Method: `process_document(raw_text, metadata)`**

```python
cleaned_text = self.clean_text(raw_text)
chunks = self.chunk_text(cleaned_text)
processed_chunks = []
for idx, chunk in enumerate(chunks):
    chunk_metadata = metadata.copy()
    chunk_metadata['chunk_id'] = idx
    processed_chunks.append({'text': chunk, 'metadata': chunk_metadata})
return processed_chunks
```
Cleans, chunks, then wraps each chunk with its metadata. `metadata.copy()` creates a copy so modifying `chunk_metadata` doesn't affect the original. `chunk_id` tracks which chunk number this is within the document.

---

### FILE: `backend/rag/prompts/prompt_templates.py`

**Purpose:** Stores all LLM prompt templates as Python string constants.

**Why it exists:** Keeps prompts separate from code. Easy to modify prompts without touching logic.

**`LEGAL_QUERY_PROMPT`**
Used for general legal searches. Has `{context}` and `{query}` placeholders. Instructs the LLM to answer using only the provided context.

**`CASE_BRIEF_PROMPT`**
Used for generating structured case briefs. Has `{context}` placeholder. Instructs the LLM to produce 9 specific sections: Case Name, Facts, Legal Issue, etc.

**`CASE_COMPARISON_PROMPT`**
Used for comparing two cases. Has `{case1_name}`, `{case2_name}`, `{context1}`, `{context2}` placeholders. Instructs the LLM to produce a markdown comparison table.

**`CHATBOT_PROMPT`**
Used for the chat feature. Has `{context}` and `{question}` placeholders.

**`LEGAL_ACT_PROMPT`**
Used for constitutional article queries. Has `{context}` placeholder.

All templates use Python's `.format()` method for placeholder substitution: `LEGAL_QUERY_PROMPT.format(context="...", query="...")`.

---

### FILE: `backend/scrapers/indian_kanoon_scraper.py`

**Purpose:** Scrapes Indian Kanoon (indiankanoon.org) in real-time to fetch legal case judgments.

**Why it exists:** The local ChromaDB database starts empty. This scraper fetches real legal documents on demand.

**Imports:**

```python
import requests
```
HTTP library for making web requests. `requests.get(url)` fetches a webpage.

```python
from bs4 import BeautifulSoup
```
HTML parsing library. Converts raw HTML string into a navigable tree structure.

```python
import time
```
Used for `time.sleep(1)` — pauses execution for 1 second between requests (rate limiting, to be polite to the server).

```python
from urllib.parse import quote_plus
```
URL-encodes query strings. Converts `"Section 420 IPC"` to `"Section+420+IPC"` for use in URLs.

**Class attributes:**

```python
BASE_URL = "https://indiankanoon.org"
HEADERS = {
    "User-Agent": "Mozilla/5.0 ...",
    "Accept": "text/html,...",
    ...
}
```
`BASE_URL` is the root URL. `HEADERS` mimics a real browser request. Without proper headers, many websites block automated requests (returning 403 Forbidden or empty pages).

**Method: `search_cases(query, max_results=5)`**

```python
encoded = quote_plus(query)
search_url = f"{self.BASE_URL}/search/?formInput={encoded}&pagenum=0"
```
Builds the search URL. `quote_plus` encodes spaces as `+` and special characters as `%XX`.

```python
response = requests.get(search_url, headers=self.HEADERS, timeout=20)
soup = BeautifulSoup(response.content, "html.parser")
```
Fetches the page. `response.content` is the raw bytes. `BeautifulSoup` parses it. `"html.parser"` is Python's built-in HTML parser.

```python
result_divs = soup.find_all("div", class_="result")
for div in result_divs[:max_results]:
    a = div.find("a", class_="result_title") or div.find("a", href=True)
```
Finds all `<div class="result">` elements. For each, finds the title link. `or` tries the second selector if the first returns `None`.

```python
if href and name and len(name) > 5:
    full_url = self.BASE_URL + href if href.startswith("/") else href
    cases.append({"name": name, "url": full_url})
```
Validates the link. Prepends `BASE_URL` if href is relative (starts with `/`). Appends to results list.

**Method: `get_case_details(case_url)`**

```python
selectors = [
    ("div", "judgments"),
    ("div", "doc_content"),
    ("div", "judgment"),
    ("div", "judgement"),
    ("div", "body"),
]
for tag, cls in selectors:
    div = soup.find(tag, class_=cls)
    if div:
        judgement_text = div.get_text(separator="\n", strip=True)
        if len(judgement_text) > 200:
            break
```
Tries multiple CSS selectors in order. Indian Kanoon's HTML structure varies. `get_text(separator="\n")` extracts all text content, inserting newlines between elements. Stops when it finds text longer than 200 characters.

---

### FILE: `backend/scrapers/bareacts_scraper.py`

**Purpose:** Scrapes BareActs Live (bareactslive.com) for constitutional articles and legal act text.

**Why it exists:** Provides a second data source alongside Indian Kanoon for more comprehensive coverage.

**Method: `search_acts(query, max_results=3)`**

```python
search_url = f"{self.BASE_URL}/?s={query.replace(' ', '+')}"
```
Uses the site's built-in search. `?s=` is WordPress's search parameter.

```python
for link in links:
    href = link.get("href", "")
    if (
        self.BASE_URL in href
        and any(kw in href.lower() for kw in ["act", "ipc", "section", "article", "code", "rule", "law"])
    ):
```
Filters links to only include legal content URLs. `any(kw in href.lower() for kw in [...])` checks if any keyword appears in the URL.

**Method: `get_page_content(url)`**

```python
for selector in ["div.entry-content", "div.post-content", "article", "div.content", "main"]:
    tag, _, cls = selector.partition(".")
    div = soup.find(tag, class_=cls) if cls else soup.find(tag)
```
`selector.partition(".")` splits `"div.entry-content"` into `("div", ".", "entry-content")`. Tries multiple content containers in order of specificity.

---

## 3. Frontend Files

---

### FILE: `frontend/.env`

**Purpose:** Stores Supabase credentials for the frontend. Vite reads this file at build time.

**Line-by-line:**

```
VITE_SUPABASE_URL=https://...supabase.co
```
The URL of your Supabase project. Must start with `VITE_` for Vite to expose it to the browser. Without this prefix, the variable is not accessible in React code.

```
VITE_SUPABASE_ANON_KEY=eyJ...
```
The public anonymous key for Supabase. This key is safe to expose in the browser — it only allows operations permitted by Supabase Row Level Security rules.

---

### FILE: `frontend/src/services/supabase.js`

**Purpose:** Creates and exports the Supabase client instance used for authentication throughout the frontend.

**Why it exists:** The Supabase client must be created once and reused. Creating it in every component would be wasteful.

**Line-by-line:**

```javascript
import { createClient } from '@supabase/supabase-js'
```
Imports `createClient` from the official Supabase JavaScript SDK. This function creates a configured Supabase client.

```javascript
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY
```
`import.meta.env` is Vite's way of accessing environment variables. Only variables prefixed with `VITE_` are available here.

```javascript
if (!supabaseUrl || !supabaseAnonKey) {
  console.error('Missing Supabase environment variables. Check your .env file.')
}
```
Validation check. If either variable is missing, logs an error to the browser console. The app will still try to run but auth will fail.

```javascript
export const supabase = createClient(supabaseUrl, supabaseAnonKey)
```
Creates the Supabase client with the project URL and anon key. Exports it as a named export. Other files import it as: `import { supabase } from '@/services/supabase'`.

---

### FILE: `frontend/src/services/api.js`

**Purpose:** Configures the Axios HTTP client and exports functions for every backend API call.

**Why it exists:** Centralizes all API communication. Pages don't need to know the backend URL or how to attach auth headers.

**Line-by-line:**

```javascript
import axios from 'axios';
```
Imports the Axios library. Axios is a promise-based HTTP client with better features than the native `fetch` API (interceptors, automatic JSON parsing, etc.).

```javascript
import { supabase } from './supabase';
```
Imports the Supabase client to get the current user's JWT token.

```javascript
const API_BASE_URL = 'http://localhost:8000/api/v1';
```
The base URL for all API calls. In production, this would be changed to the deployed backend URL.

```javascript
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});
```
Creates a custom Axios instance with default configuration. `baseURL` means all requests automatically prepend this URL. `Content-Type: application/json` tells the server we're sending JSON.

```javascript
api.interceptors.request.use(async (config) => {
  const { data: { session } } = await supabase.auth.getSession();
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }
  return config;
});
```
An interceptor runs before every request. `supabase.auth.getSession()` gets the current logged-in user's session. `session?.access_token` uses optional chaining — if `session` is null, it returns `undefined` instead of throwing an error. If a token exists, adds it as `Authorization: Bearer <token>` header. Must `return config` to allow the request to proceed.

```javascript
export const legalQuery = async (query) => {
  const response = await api.post('/legal-query', { query });
  return response.data;
};
```
`api.post('/legal-query', { query })` sends a POST request to `http://localhost:8000/api/v1/legal-query` with body `{"query": "..."}`. `response.data` is the parsed JSON response body (Axios automatically parses JSON).

```javascript
export const exportToDOCX = async (caseName) => {
  const response = await api.post('/export/docx',
    { case_name: caseName },
    { responseType: 'blob' }
  );
  return response.data;
};
```
`responseType: 'blob'` tells Axios to treat the response as binary data (a Blob object) instead of JSON. This is required for file downloads.

---

### FILE: `frontend/src/App.jsx`

**Purpose:** The root React component. Sets up routing, manages authentication state, and protects routes.

**Why it exists:** Every React app needs a root component that defines the overall structure and navigation.

**Imports:**

```javascript
import { useState, useEffect } from 'react';
```
`useState` manages component state (variables that trigger re-renders when changed). `useEffect` runs side effects (code that runs after render, like API calls).

```javascript
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
```
`BrowserRouter` enables client-side routing using the browser's History API. `Routes` is a container for `Route` elements. `Route` maps a URL path to a component. `Navigate` programmatically redirects to another route.

```javascript
import { supabase } from './services/supabase';
```
Supabase client for auth state management.

**Component: `ProtectedRoute`**

```javascript
function ProtectedRoute({ children, session, loading }) {
  if (loading) {
    return <div>Loading...</div>;
  }
  return session ? children : <Navigate to="/login" />;
}
```
`children` is whatever is wrapped inside `<ProtectedRoute>`. If still loading auth state, shows loading screen. If `session` exists (user is logged in), renders `children`. Otherwise redirects to `/login`. `Navigate` is a component that triggers a redirect when rendered.

**Component: `App`**

```javascript
const [session, setSession] = useState(null);
const [loading, setLoading] = useState(true);
```
`session` holds the Supabase session object (or null if not logged in). `loading` is true while we're checking if the user is already logged in.

```javascript
useEffect(() => {
  supabase.auth.getSession().then(({ data: { session } }) => {
    setSession(session);
    setLoading(false);
  });
```
`useEffect` with empty dependency array `[]` runs once after the component mounts. `getSession()` checks if there's an existing session (e.g., user was logged in before and refreshed the page). Destructuring `{ data: { session } }` extracts the session from the nested response object.

```javascript
  const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
    setSession(session);
  });
  return () => subscription.unsubscribe();
```
`onAuthStateChange` fires whenever auth state changes (login, logout, token refresh). Updates `session` state accordingly. The return function is a cleanup — unsubscribes when the component unmounts to prevent memory leaks.

```javascript
<Route path="/login" element={session ? <Navigate to="/" /> : <Login />} />
```
If user is already logged in and tries to visit `/login`, redirect to home. Otherwise show Login page.

```javascript
<Route path="/*" element={
  <ProtectedRoute session={session} loading={loading}>
    <div className="min-h-screen">
      <Navbar session={session} />
      <Routes>
        <Route path="/" element={<Home />} />
        ...
      </Routes>
    </div>
  </ProtectedRoute>
} />
```
`path="/*"` matches all paths not matched above. Wraps all main pages in `ProtectedRoute`. Passes `session` to `Navbar` so it can show the user's email.

---

### FILE: `frontend/src/pages/Login.jsx`

**Purpose:** The login page. Collects email and password, authenticates with Supabase.

**State variables:**

```javascript
const [email, setEmail] = useState('');
const [password, setPassword] = useState('');
const [error, setError] = useState('');
const [loading, setLoading] = useState(false);
```
`email` and `password` are controlled input values. `error` stores error messages to display. `loading` disables the button during the API call.

```javascript
const navigate = useNavigate();
```
`useNavigate` hook returns a function to programmatically navigate to a different route.

**Handler: `handleLogin`**

```javascript
const handleLogin = async (e) => {
  e.preventDefault();
```
`e.preventDefault()` stops the form from doing its default HTML behavior (page reload on submit).

```javascript
  const { error } = await supabase.auth.signInWithPassword({ email, password });
```
Calls Supabase's sign-in method. Sends email and password to Supabase servers. Returns `{ data, error }`. We only destructure `error` here.

```javascript
  if (error) {
    setError(error.message);
  } else {
    navigate('/');
  }
```
If Supabase returns an error (wrong password, user not found), display it. Otherwise navigate to home. The `onAuthStateChange` listener in `App.jsx` will automatically update the session state.

**JSX:**

```javascript
{error && (
  <div className="bg-red-50 border border-red-200 text-red-700 ...">
    {error}
  </div>
)}
```
Conditional rendering. `{error && <div>}` only renders the div if `error` is a non-empty string (truthy).

```javascript
<Button type="submit" disabled={loading}>
  {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
  {loading ? 'Logging in...' : 'Login'}
</Button>
```
Button is disabled during loading. Shows a spinning icon and different text while loading.

---

### FILE: `frontend/src/pages/Signup.jsx`

**Purpose:** The signup page. Collects user details and creates a new Supabase account.

**State:**

```javascript
const [formData, setFormData] = useState({
  name: '', email: '', password: '', confirmPassword: '',
});
```
Groups all form fields into a single state object.

```javascript
onChange={(e) => setFormData({ ...formData, name: e.target.value })}
```
`...formData` spreads all existing fields, then overrides just `name`. This pattern updates one field without losing others.

**Handler: `handleSignup`**

```javascript
if (formData.password !== formData.confirmPassword) {
  setError('Passwords do not match');
  return;
}
if (formData.password.length < 6) {
  setError('Password must be at least 6 characters');
  return;
}
```
Client-side validation before calling Supabase. `return` stops execution if validation fails.

```javascript
const { data, error } = await supabase.auth.signUp({
  email: formData.email,
  password: formData.password,
  options: {
    data: { full_name: formData.name },
  },
});
```
Creates a new user in Supabase. `options.data` stores extra user metadata (full name) in Supabase's `auth.users` table under `raw_user_meta_data`.

```javascript
} else if (data.session) {
  navigate('/');
} else {
  setMessage('Account created! Check your email to confirm...');
}
```
If Supabase returns a session immediately (email confirmation disabled), navigate to home. Otherwise show a message to check email.

---

### FILE: `frontend/src/pages/Search.jsx`

**Purpose:** The legal case search page. Allows users to search for legal topics and view AI-generated answers.

**State:**

```javascript
const [dynamicRagActive, setDynamicRagActive] = useState(false);
```
Controls whether to show the "Dynamic RAG: Fetching..." indicator.

**Handler: `handleSearch`**

```javascript
const timer = setTimeout(() => {
  if (loading) setDynamicRagActive(true);
}, 2000);
```
`setTimeout` schedules a function to run after 2000ms (2 seconds). If the request is still loading after 2 seconds, shows the Dynamic RAG indicator. This gives visual feedback that the system is fetching from the web.

```javascript
const hasLiveFetch = data.sources?.some(s => s.fetched_live);
```
`Array.some()` returns true if at least one element matches the condition. `s.fetched_live` is set to `true` by the scraper when a document was fetched live (not from cache).

```javascript
clearTimeout(timer);
```
Cancels the 2-second timer if the request completed before it fired.

```javascript
setTimeout(() => setDynamicRagActive(false), 3000);
```
Hides the Dynamic RAG indicator 3 seconds after the response arrives.

**Handler: `handleExport`**

```javascript
const blob = await exportToDOCX(query);
const url = window.URL.createObjectURL(blob);
const a = document.createElement('a');
a.href = url;
a.download = `${query.replace(/\s+/g, '_')}.docx`;
a.click();
```
`createObjectURL(blob)` creates a temporary URL pointing to the binary blob in memory. Creates an invisible `<a>` element, sets its `href` to the blob URL and `download` attribute to the filename. `.click()` programmatically triggers the download. `\s+` regex replaces spaces with underscores in the filename.

**Sources display:**

```javascript
{source.fetched_live && (
  <span className="... bg-green-100 text-green-700 ...">
    <Zap className="h-3 w-3" /> Live
  </span>
)}
```
Shows a green "Live" badge next to sources that were fetched in real-time from Indian Kanoon.

---

### FILE: `frontend/src/pages/Compare.jsx`

**Purpose:** Allows users to compare two legal cases side by side.

**State:**

```javascript
const [case1, setCase1] = useState('');
const [case2, setCase2] = useState('');
const [result, setResult] = useState(null);
```
Two separate state variables for the case names. `result` holds the comparison response.

**Handler: `handleCompare`**

```javascript
if (!case1.trim() || !case2.trim()) return;
```
Prevents submission if either field is empty or only whitespace. `trim()` removes whitespace, empty string is falsy.

```javascript
const data = await compareCases(case1, case2);
setResult(data);
```
Calls the API with both case names. The backend retrieves context for each case separately, then generates a comparison table.

---

### FILE: `frontend/src/pages/Chat.jsx`

**Purpose:** A conversational AI chat interface for asking legal questions.

**State:**

```javascript
const [messages, setMessages] = useState([
  { role: 'assistant', content: 'Hello! I\'m your legal research assistant...' }
]);
```
Array of message objects. Each has `role` (`'user'` or `'assistant'`) and `content` (text). Initialized with a welcome message.

```javascript
const messagesEndRef = useRef(null);
```
`useRef` creates a mutable reference to a DOM element. Used to scroll to the bottom of the chat.

```javascript
const scrollToBottom = () => {
  messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
};
useEffect(() => { scrollToBottom(); }, [messages]);
```
`scrollIntoView` scrolls the referenced element into view. `behavior: 'smooth'` animates the scroll. `useEffect` with `[messages]` dependency runs every time `messages` changes (new message added).

**Handler: `handleSend`**

```javascript
const userMessage = { role: 'user', content: input };
setMessages((prev) => [...prev, userMessage]);
setInput('');
```
Immediately adds the user's message to the chat (optimistic update — don't wait for API). Clears the input field.

```javascript
const history = messages.map(m => ({ role: m.role, content: m.content }));
const data = await sendChatMessage(input, history);
```
Sends the full conversation history to the backend so the AI has context of previous messages.

```javascript
setMessages((prev) => [...prev, { role: 'assistant', content: data.answer }]);
```
Appends the AI's response to the messages array. `prev` is the current state value (functional update pattern, safer than using `messages` directly).

**Message rendering:**

```javascript
className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
```
User messages align right (`justify-end`), assistant messages align left (`justify-start`). This creates the classic chat bubble layout.

```javascript
<div ref={messagesEndRef} />
```
An invisible div at the bottom of the message list. `scrollIntoView` targets this element to scroll to the bottom.

---

### FILE: `frontend/src/pages/Acts.jsx`

**Purpose:** Browse constitutional articles and IPC sections, or search any custom legal topic.

**Key data structure:**

```javascript
const ACT_CATEGORIES = [
  {
    category: 'Fundamental Rights (Part III)',
    acts: [
      { id: 1, name: 'Article 14 – Equality before law', query: 'Article 14 equality before law' },
      ...
    ],
  },
  ...
];
```
A nested array of categories, each containing acts. Each act has an `id`, display `name`, and the actual `query` sent to the backend.

**State:**

```javascript
const [expandedCategories, setExpandedCategories] = useState({ 0: true });
```
Object tracking which categories are expanded. Key is category index, value is boolean. `{ 0: true }` means first category is expanded by default.

**Handler: `toggleCategory`**

```javascript
const toggleCategory = (idx) => {
  setExpandedCategories((prev) => ({ ...prev, [idx]: !prev[idx] }));
};
```
`[idx]` is computed property name — uses the variable `idx` as the key. `!prev[idx]` toggles the boolean. Spreads existing state and overrides just the clicked category.

**Custom search:**

```javascript
const handleCustomSearch = async (e) => {
  e.preventDefault();
  setSelectedAct({ name: `Custom: ${customQuery}`, query: customQuery });
  const data = await legalQuery(customQuery);
  setResult(data);
};
```
Creates a synthetic act object with the custom query. Calls the same `legalQuery` API function used by the quick-access buttons.

---

### FILE: `frontend/src/components/Navbar.jsx`

**Purpose:** The navigation bar shown at the top of all protected pages.

**Props:**

```javascript
export default function Navbar({ session }) {
```
Receives `session` from `App.jsx`. Used to display the logged-in user's email and show the logout button.

**Handler: `handleLogout`**

```javascript
const handleLogout = async () => {
  await supabase.auth.signOut();
  navigate('/login');
};
```
`supabase.auth.signOut()` invalidates the session on Supabase's servers and clears local storage. Then navigates to login. The `onAuthStateChange` listener in `App.jsx` will set `session` to `null`, causing `ProtectedRoute` to redirect.

**Conditional rendering:**

```javascript
{session && (
  <div className="flex items-center gap-4">
    <span className="text-blue-200 text-sm">{session.user.email}</span>
    <button onClick={handleLogout}>Logout</button>
  </div>
)}
```
Only shows email and logout button if user is logged in.

---

### FILE: `frontend/src/components/Card.jsx`

**Purpose:** A reusable white card container with rounded corners and shadow.

**Line-by-line:**

```javascript
import { cn } from '@/utils/cn';
```
Imports a utility function for merging CSS class names. `@/` is an alias for `src/` configured in Vite.

```javascript
export default function Card({ children, className, ...props }) {
```
`children` is the content inside `<Card>...</Card>`. `className` allows passing additional CSS classes. `...props` captures any other HTML attributes (like `onClick`, `id`, etc.) and passes them to the div.

```javascript
<div
  className={cn(
    'bg-white rounded-xl shadow-lg p-6 border border-gray-100',
    className
  )}
  {...props}
>
```
`cn()` merges the default classes with any additional `className` passed as prop. `{...props}` spreads all other props onto the div element.

---

### FILE: `frontend/src/components/Button.jsx`

**Purpose:** A reusable button with three style variants.

**Line-by-line:**

```javascript
export default function Button({ children, variant = 'primary', className, ...props }) {
```
`variant = 'primary'` sets the default variant if none is provided.

```javascript
const baseStyles = 'px-4 py-2 rounded-lg font-medium transition-all duration-200 disabled:opacity-50';
```
Styles applied to all variants. `disabled:opacity-50` is a Tailwind modifier — when the button has `disabled` attribute, reduces opacity to 50%.

```javascript
const variants = {
  primary: 'bg-blue-600 hover:bg-blue-700 text-white shadow-md hover:shadow-lg',
  secondary: 'bg-gray-200 hover:bg-gray-300 text-gray-800',
  outline: 'border-2 border-blue-600 text-blue-600 hover:bg-blue-50',
};
```
Object mapping variant names to Tailwind class strings.

```javascript
className={cn(baseStyles, variants[variant], className)}
```
Merges base styles + variant styles + any custom classes.

---

### FILE: `frontend/src/components/Input.jsx`

**Purpose:** A reusable styled text input component.

```javascript
export default function Input({ className, ...props }) {
  return (
    <input
      className={cn(
        'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition',
        className
      )}
      {...props}
    />
  );
}
```
`focus:ring-2 focus:ring-blue-500` adds a blue ring when the input is focused. `focus:border-transparent` removes the default border on focus (replaced by the ring). `outline-none` removes the browser's default focus outline. `{...props}` passes `type`, `value`, `onChange`, `placeholder`, etc. to the native input element.

---

## 4. Final Architecture Summary

### How Everything Connects

```
Browser (React App - port 3000)
│
├── supabase.js ──────────────────────────────► Supabase Cloud
│   (auth client)                               (user database, JWT issuer)
│
├── api.js ────────────────────────────────────► FastAPI Backend (port 8000)
│   (axios + JWT interceptor)                   │
│                                               ├── routes.py
│                                               │   └── verify_token (auth.py)
│                                               │       └── rag_service.py
│                                               │           ├── embedding_service.py
│                                               │           │   └── all-MiniLM-L6-v2 (local model)
│                                               │           ├── vector_store.py
│                                               │           │   └── ChromaDB (chroma_db/)
│                                               │           ├── indian_kanoon_scraper.py
│                                               │           │   └── indiankanoon.org (live)
│                                               │           ├── bareacts_scraper.py
│                                               │           │   └── bareactslive.com (live)
│                                               │           └── llm_service.py
│                                               │               ├── Groq API (primary)
│                                               │               └── Gemini API (fallback)
│                                               └── document_export.py
│                                                   └── exports/ folder (DOCX files)
```

### Complete Data Flow for a Search Query

```
Step 1:  User types "Section 420 IPC" in Search.jsx
Step 2:  handleSearch() calls legalQuery("Section 420 IPC")
Step 3:  api.js interceptor gets JWT from Supabase session
Step 4:  POST http://localhost:8000/api/v1/legal-query
         Body: {"query": "Section 420 IPC"}
         Header: Authorization: Bearer eyJ...
Step 5:  routes.py receives request
Step 6:  verify_token() runs (auth.py) — returns user dict
Step 7:  rag_service.legal_query("Section 420 IPC") called
Step 8:  embedding_service.generate_embedding("Section 420 IPC")
         → [0.23, 0.87, -0.12, ...] (384 floats)
Step 9:  vector_store.search([0.23, 0.87, ...], top_k=5)
         → ChromaDB cosine similarity search
Step 10: If insufficient results:
         → indian_kanoon_scraper.search_cases("Section 420 IPC")
         → Fetches indiankanoon.org/search/?formInput=Section+420+IPC
         → Parses HTML, finds case links
         → get_case_details(url) for each case
         → document_processor.process_document(judgment_text)
         → Splits into 800-word chunks with 100-word overlap
         → embedding_service.generate_embeddings_batch(chunks)
         → vector_store.add_documents(embeddings, chunks, metadata)
Step 11: context = joined document chunks
Step 12: llm_service.generate_with_context(query, context, LEGAL_QUERY_PROMPT)
         → LEGAL_QUERY_PROMPT.format(context=context, query=query)
         → groq_client.chat.completions.create(model="llama-3.3-70b-versatile", ...)
         → If Groq fails: gemini_client.models.generate_content(...)
Step 13: Returns {"answer": "...", "sources": [...]}
Step 14: LegalResponse(**result) validated by Pydantic
Step 15: JSON response sent back to browser
Step 16: Search.jsx setResult(data)
Step 17: React re-renders, displays answer and sources
```

### Key Design Patterns Used

**Singleton Pattern:** `config`, `llm_service`, `rag_service`, `vector_store`, `embedding_service`, `scraper` — all created once and imported everywhere.

**Dependency Injection:** FastAPI's `Depends(verify_token)` injects auth into routes without routes knowing the auth implementation.

**Fallback Chain:** Groq → Gemini → Error message. Each level catches exceptions from the previous.

**Lazy Loading:** Gemini client imported inside `__init__` to avoid crash if package not installed.

**Interceptor Pattern:** Axios request interceptor automatically attaches JWT to every request without each function needing to handle it.

**Controlled Components:** React inputs use `value` + `onChange` to keep state in sync with UI.

**Optimistic Updates:** Chat page adds user message immediately before API response arrives.
