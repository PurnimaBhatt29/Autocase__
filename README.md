# AutoCase - AI-Powered Legal Research Platform

A full-stack Indian legal research platform using **Dynamic RAG (Retrieval-Augmented Generation)** to provide AI-powered legal insights grounded in real legal documents. The system automatically expands its knowledge base by fetching new data when needed.

## Features

- **Legal Case Search** - Search through legal cases and judgements with real-time fetching
- **Case Comparison** - Compare two legal cases side by side with structured analysis
- **Constitutional Articles** - Explore legal acts and articles with custom search
- **AI Chatbot** - Ask legal questions to the AI assistant
- **Document Export** - Download case briefs as DOCX files
- **Authentication** - Real authentication via Supabase (email + password)
- **Dynamic RAG** - Self-learning system that expands its knowledge base automatically

## Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| FastAPI | 
| Python 3.12 | Runtime |
| Groq API (`llama-3.3-70b-versatile`) | Primary LLM |
| Google Gemini (`gemini-2.0-flash`) | Fallback LLM |
| ChromaDB | Vector database (persisted) |
| sentence-transformers (`all-MiniLM-L6-v2`) | Local text embeddings |
| LangChain | 
| BeautifulSoup4 | Web scraping |
| python-docx | Word file export |
| Supabase login 

### Frontend
| Technology | Purpose |
|---|---|
| React 18.2 + Vite 5 | UI framework + build tool |
| Tailwind CSS 3 | Styling |
| Axios | HTTP client |
| Supabase  | Authentication |

### Data Sources
- **Indian Kanoon** (`indiankanoon.org`) — live case law scraping
- **BareActs Live** (`bareactslive.com`) — constitutional articles

---

## Dynamic RAG System

AutoCase uses a 3-layer retrieval system:

```
User Query
    ↓
Layer 1: Search ChromaDB (local vector DB)
    ↓ insufficient results?
Layer 2: Scrape Indian Kanoon live
    ↓
Layer 3: Store new docs in ChromaDB (auto-expanding)
    ↓
Hybrid reranking: semantic similarity + legal-term/title matching
    ↓
LLM generates answer with retrieved context
```

The system gets smarter with every query — new cases are permanently stored. Retrieval first obtains a larger candidate pool, then prioritizes exact legal identifiers such as article and section numbers alongside semantic similarity. It also limits repeated chunks from one source when alternatives are available.

---

## LLM Fallback Chain

```
Groq (llama-3.3-70b-versatile)  ← primary
    ↓ fails?
Gemini (gemini-2.0-flash)        ← fallback
    ↓ fails?
Error message returned
```

---

## Authentication

Authentication is handled by **Supabase**:
- Real email + password signup/login
- Session persisted in browser
- Logout invalidates session

---

## Setup

### Prerequisites
- Python 3.12+
- Node.js 18+
- Groq API key — [console.groq.com](https://console.groq.com)
- Gemini API key — [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
- Supabase project — [supabase.com](https://supabase.com)

### Backend

```bash
cd autocase/backend
python -m venv venv
.\venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Create `.env`:
```env
GROQ_API_KEY=your_groq_api_key
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
LLM_MODEL=llama-3.3-70b-versatile
CHROMA_PERSIST_DIR=./chroma_db

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash

ENABLE_DYNAMIC_RAG=true
MIN_CONFIDENCE_THRESHOLD=0.7
MIN_RESULTS_THRESHOLD=1
MAX_EXTERNAL_FETCH=3
RETRIEVAL_CANDIDATE_MULTIPLIER=3
MAX_CHUNKS_PER_SOURCE=2

SUPABASE_URL=your_supabase_project_url
SUPABASE_JWT_SECRET=your_supabase_jwt_secret
```

Populate the database with sample legal data:
```bash
python -m rag.ingestion.ingest_sample_legal_data
```

Start the server:
```bash
python main.py
```

Backend runs on `http://localhost:8000`

---

### Frontend

```bash
cd autocase/frontend
npm install
```

Create `.env`:
```env
VITE_SUPABASE_URL=your_supabase_project_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

Start the dev server:
```bash
npm run dev
```

Frontend runs on `http://localhost:3000`

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/legal-query` | Search legal documents |
| POST | `/api/v1/case-brief` | Generate structured case brief |
| POST | `/api/v1/compare-cases` | Compare two cases |
| POST | `/api/v1/chat` | Chat with AI assistant |
| POST | `/api/v1/export/docx` | Export case brief as Word file |
| GET | `/api/v1/health` | Health check |

All endpoints except `/health` require a valid Supabase JWT in the `Authorization: Bearer` header.

---

## Project Structure

```
autocase/
├── backend/
│   ├── api/routes.py             
│   ├── models/schemas.py          
request/response models
│   ├── services/
│   │   ├── config.py              # Environment config
│   │   ├── llm_service.py         # Groq + Gemini fallback
│   │   ├── rag_service.py         # RAG orchestration
│   │   ├── auth.py                
│   │   └── document_export.py     # DOCX/PDF export
│   ├── rag/
│   │   ├── embeddings/            # sentence-transformers wrapper
│   │   ├── retrieval/             # ChromaDB wrapper
│   │   ├── ingestion/             # Text chunking + data scripts
│   │   └── prompts/               # LLM prompt templates
│   ├── scrapers/
│   │   ├── indian_kanoon_scraper.py
│   │   └── bareacts_scraper.py
│   ├── chroma_db/                 # Persisted vector database
│   └── main.py                    # FastAPI app entry point
└── frontend/
    └── src/
        ├── services/
        │   ├── api.js             
        │   └── supabase.js        # Supabase client
        ├── pages/
        │   ├── Home.jsx
        │   ├── Search.jsx
        │   ├── Compare.jsx
        │   ├── Acts.jsx
        │   ├── Chat.jsx
        │   ├── Login.jsx
        │   └── Signup.jsx
        └── components/
            ├── Navbar.jsx
            ├── Card.jsx
            ├── Button.jsx
            └── Input.jsx
```

---

## Notes

- ChromaDB persists data in `chroma_db/` — data survives server restarts
- Dynamic RAG fetches from Indian Kanoon in real-time when local DB has insufficient results
- Groq automatically falls back to Gemini on any error
- Supabase JWT secret must be set in backend `.env` for production auth; omitting it runs in dev mode (no auth)


