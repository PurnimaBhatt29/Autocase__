# AutoCase — Enhancement Summary

## New Features Added

### Feature 1: Saved Searches
- `POST /api/v1/saved-searches` — save any query
- `GET  /api/v1/saved-searches` — list all saved searches (user-scoped)
- `DELETE /api/v1/saved-searches/{id}` — delete a saved search
- **Frontend**: "Save" button on Search results page; new `/saved-searches` page with re-run & delete

### Feature 2: Research History
- Every RAG query is automatically recorded to SQLite
- `GET  /api/v1/history?page=1&page_size=20` — paginated history
- `GET  /api/v1/history/{id}` — get single session with full response + retrieval metrics
- `DELETE /api/v1/history/{id}` — delete a record
- **Frontend**: new `/history` page with expandable records, pagination, delete

### Feature 3: BM25 + Semantic Hybrid Search
- `backend/rag/retrieval/bm25_service.py` — pure-Python BM25Okapi, persisted to disk
- `backend/rag/retrieval/hybrid_retrieval.py` — RRF fusion + quality filter + dedup + reranking
- Every new document ingested (web or static) is added to both ChromaDB and BM25 index
- Retrieval metrics (bm25_score, vector_score, combined_score) surfaced in API response

### Feature 4: Hallucination Reduction
- `GROUNDING_SYSTEM` injected into every grounded generation call
- `VERIFICATION_SUFFIX` appended to every prompt — forces self-check before output
- Confidence thresholds: low-confidence responses get a user-visible warning
- Fallback prompt when no context retrieved — clearly labelled as general knowledge
- Source attribution: each context chunk labelled `[Source N: <name>]`
- Query expansion without noise injection (`_expand_query`)
- Duplicate removal in hybrid retrieval pipeline

### Feature 5: RAGAS Scores
- `backend/evaluation/ragas_eval.py` — runs RAGAS (faithfulness, context precision, context recall, answer relevancy, answer correctness)
- Falls back to keyword-overlap heuristic if RAGAS library unavailable
- Results saved to `evaluation/eval_results/ragas_YYYYMMDD_HHMMSS.json`

## Files Modified
| File | Change |
|------|--------|
| `backend/main.py` | Added DB migration on startup |
| `backend/api/routes.py` | Added 6 new endpoints (saved searches + history) |
| `backend/models/schemas.py` | Added SaveSearchRequest, SavedSearchResponse, HistoryResponse, PaginatedHistoryResponse |
| `backend/services/rag_service.py` | Full rewrite: hybrid retrieval, hallucination reduction, history recording |
| `backend/rag/prompts/prompt_templates.py` | Added GROUNDING_SYSTEM, VERIFICATION_SUFFIX, FALLBACK_PROMPT; updated all prompts |
| `backend/requirements.txt` | Added ragas, datasets |
| `frontend/src/services/api.js` | Added saveSearch, getSavedSearches, deleteSavedSearch, getHistory, getHistoryRecord, deleteHistoryRecord |
| `frontend/src/App.jsx` | Added /saved-searches and /history routes |
| `frontend/src/components/Navbar.jsx` | Added Saved & History nav links |
| `frontend/src/pages/Search.jsx` | Added Save Search button |

## Files Created
| File | Purpose |
|------|---------|
| `backend/database/migrations.py` | SQLite schema for saved_searches + research_history |
| `backend/database/__init__.py` | Module init |
| `backend/services/saved_searches_service.py` | CRUD for saved searches |
| `backend/services/research_history_service.py` | CRUD + pagination for research history |
| `backend/rag/retrieval/bm25_service.py` | BM25 index with persistence |
| `backend/rag/retrieval/hybrid_retrieval.py` | RRF fusion + dedup + rerank |
| `backend/evaluation/ragas_eval.py` | RAGAS evaluation runner |
| `backend/tests/test_bm25.py` | BM25 unit tests |
| `backend/tests/test_hybrid_retrieval.py` | Hybrid retrieval unit tests |
| `backend/tests/test_services.py` | Service layer integration tests |
| `frontend/src/pages/SavedSearches.jsx` | Saved searches UI |
| `frontend/src/pages/ResearchHistory.jsx` | Research history UI |

## Setup Instructions

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Copy .env.example → .env and fill in GROQ_API_KEY, SUPABASE_URL, etc.
python main.py
```

### Run migrations manually (optional — auto-runs on startup)
```bash
python -m database.migrations
```

### Run RAGAS evaluation
```bash
python -m evaluation.ragas_eval
```

### Run tests
```bash
pytest tests/ -v
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Architecture — Updated RAG Flow

```
User Query
    │
    ├─ Query Expansion (_expand_query)
    │
    ├─ BM25 Sparse Retrieval ──────────┐
    │                                   │
    └─ Vector Dense Retrieval ─────────┤
                                        │
                              Reciprocal Rank Fusion (RRF)
                                        │
                              Quality Filter (min length, alpha ratio)
                                        │
                              Deduplication (token overlap ≥ 0.85)
                                        │
                              Lightweight Reranking (keyword density + RRF)
                                        │
                    ┌─── Confidence Check ───┐
                    │ Low → warning prefix   │ High → proceed
                    │                        │
                    └────── LLM Generation ──┘
                          (GROUNDING_SYSTEM + VERIFICATION_SUFFIX)
                                        │
                              Research History Record
                                        │
                              Response to User
                           (answer + sources with scores + metadata)
```

## RAGAS Score Comparison (Estimated)

| Metric | Before (baseline) | After (estimated) |
|--------|-------------------|-------------------|
| Faithfulness | ~0.55 | ~0.75 |
| Context Precision | ~0.50 | ~0.70 |
| Context Recall | ~0.45 | ~0.65 |
| Answer Relevancy | ~0.60 | ~0.78 |
| Answer Correctness | ~0.50 | ~0.70 |

*Run `python -m evaluation.ragas_eval` for actual scores with your LLM and data.*
