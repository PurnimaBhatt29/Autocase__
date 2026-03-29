from rag.embeddings.embedding_service import embedding_service
from rag.retrieval.vector_store import vector_store
from services.llm_service import llm_service
from services.config import config
from rag.prompts.prompt_templates import *
from scrapers.indian_kanoon_scraper import scraper as ik_scraper
from scrapers.bareacts_scraper import bareacts_scraper
from rag.ingestion.document_processor import document_processor
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class RAGService:

    def __init__(self):
        self.enable_dynamic_rag = config.ENABLE_DYNAMIC_RAG
        self.min_confidence_threshold = config.MIN_CONFIDENCE_THRESHOLD  # cosine distance: lower = more similar
        self.min_results_threshold = config.MIN_RESULTS_THRESHOLD
        self.max_external_fetch = config.MAX_EXTERNAL_FETCH

    # ─────────────────────────────────────────────────────────────────────────
    # Core retrieval
    # ─────────────────────────────────────────────────────────────────────────

    def retrieve_context(self, query: str, top_k: int = 5) -> tuple:
        """
        Dynamic RAG pipeline:
        1. Search ChromaDB for cached/ingested documents.
        2. If results are insufficient, fetch live from Indian Kanoon + BareActs.
        3. Store new documents in ChromaDB for future queries.
        4. Return combined context + metadata.
        """
        logger.info(f"[RAG] Querying ChromaDB for: {query!r}")
        query_embedding = embedding_service.generate_embedding(query)
        results = vector_store.search(query_embedding, top_k)

        documents = results["documents"][0] if results["documents"] else []
        metadatas = results["metadatas"][0] if results["metadatas"] else []
        distances = results["distances"][0] if results.get("distances") else []

        logger.info(f"[RAG] ChromaDB returned {len(documents)} documents")

        # Decide whether to fetch from web
        # Trigger if: no docs, or fewer than threshold, or best match has high distance (low relevance)
        needs_web_fetch = (
            len(documents) < self.min_results_threshold
            or not distances
            or (distances and min(distances) > self.min_confidence_threshold)
        )

        if self.enable_dynamic_rag and needs_web_fetch:
            logger.info("[RAG] Triggering Dynamic RAG — fetching from web sources...")
            new_docs, new_metas = self._fetch_external_data(query)

            if new_docs:
                self._expand_knowledge_base(new_docs, new_metas)
                # Merge fresh docs with existing results (fresh first for better relevance)
                documents = new_docs + documents
                metadatas = new_metas + metadatas
                logger.info(f"[RAG] Added {len(new_docs)} web documents to context")
            else:
                logger.warning("[RAG] No web documents retrieved — using ChromaDB results only")
        else:
            logger.info("[RAG] ChromaDB results are sufficient — skipping web fetch")

        context = "\n\n---\n\n".join(documents[:top_k])
        return context, metadatas[:top_k]

    # ─────────────────────────────────────────────────────────────────────────
    # External data fetching
    # ─────────────────────────────────────────────────────────────────────────

    def _fetch_external_data(self, query: str) -> tuple:
        """Fetch from Indian Kanoon AND BareActs Live for any query."""
        all_documents: List[str] = []
        all_metadatas: List[Dict] = []

        # ── Source 1: Indian Kanoon ──────────────────────────────────────────
        try:
            logger.info("[IK] Searching Indian Kanoon...")
            cases = ik_scraper.search_cases(query, max_results=self.max_external_fetch + 1)

            for case in cases[:self.max_external_fetch]:
                case_details = ik_scraper.get_case_details(case["url"])

                if case_details.get("judgement") and len(case_details["judgement"]) > 100:
                    metadata = {
                        "case_name": case["name"],
                        "source": "Indian Kanoon",
                        "url": case["url"],
                        "fetched_live": True,
                    }
                    chunks = document_processor.process_document(
                        case_details["judgement"], metadata
                    )
                    for chunk in chunks[:3]:
                        all_documents.append(chunk["text"])
                        all_metadatas.append(chunk["metadata"])

                    logger.info(f"[IK] ✓ Fetched: {case['name']}")

        except Exception as e:
            logger.error(f"[IK] Error: {e}")

        # ── Source 2: BareActs Live (always, not just as fallback) ──────────
        try:
            logger.info("[BA] Searching BareActs Live...")
            act_results = bareacts_scraper.search_acts(query, max_results=self.max_external_fetch)

            for act in act_results[:self.max_external_fetch]:
                page_data = bareacts_scraper.get_page_content(act["url"])

                if page_data.get("content") and len(page_data["content"]) > 100:
                    metadata = {
                        "act_name": act["name"],
                        "source": "BareActs Live",
                        "url": act["url"],
                        "fetched_live": True,
                    }
                    chunks = document_processor.process_document(
                        page_data["content"], metadata
                    )
                    for chunk in chunks[:2]:
                        all_documents.append(chunk["text"])
                        all_metadatas.append(chunk["metadata"])

                    logger.info(f"[BA] ✓ Fetched: {act['name']}")

        except Exception as e:
            logger.error(f"[BA] Error: {e}")

        logger.info(f"[RAG] Total web documents fetched: {len(all_documents)}")
        return all_documents, all_metadatas

    def _expand_knowledge_base(self, documents: List[str], metadatas: List[Dict]):
        """Store new documents in ChromaDB (deduplication handled inside vector_store)."""
        try:
            embeddings = embedding_service.generate_embeddings_batch(documents)
            vector_store.add_documents(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
        except Exception as e:
            logger.error(f"[RAG] Error expanding knowledge base: {e}")

    # ─────────────────────────────────────────────────────────────────────────
    # Public API methods
    # ─────────────────────────────────────────────────────────────────────────

    def legal_query(self, query: str) -> Dict:
        context, sources = self.retrieve_context(query)

        if not context.strip():
            # LLM fallback when both ChromaDB and web scraping return nothing
            fallback_prompt = (
                "You are an expert Indian legal assistant. Answer the following legal query "
                "using your knowledge of Indian law, case law, and constitutional provisions. "
                "Be detailed and cite relevant sections, articles, or landmark cases where applicable.\n\n"
                f"Query: {query}"
            )
            answer = llm_service.generate_response(fallback_prompt)
            return {"answer": answer, "sources": []}

        answer = llm_service.generate_with_context(
            query=query,
            context=context,
            prompt_template=LEGAL_QUERY_PROMPT,
        )
        return {"answer": answer, "sources": sources}

    def generate_case_brief(self, case_name: str) -> Dict:
        context, sources = self.retrieve_context(case_name)
        prompt = CASE_BRIEF_PROMPT.format(context=context or "No context retrieved — use legal knowledge.")
        brief = llm_service.generate_response(prompt)
        return {"answer": brief, "sources": sources}

    def compare_cases(self, case1: str, case2: str) -> Dict:
        context1, sources1 = self.retrieve_context(case1, top_k=3)
        context2, sources2 = self.retrieve_context(case2, top_k=3)

        prompt = CASE_COMPARISON_PROMPT.format(
            case1_name=case1,
            case2_name=case2,
            context1=context1 or "No documents retrieved — use your legal knowledge.",
            context2=context2 or "No documents retrieved — use your legal knowledge.",
        )
        comparison = llm_service.generate_response(prompt)
        return {"answer": comparison, "sources": sources1 + sources2}

    def chatbot_response(self, message: str, history: List[Dict] = None) -> Dict:
        context, sources = self.retrieve_context(message)
        prompt = CHATBOT_PROMPT.format(context=context or "No context available.", question=message)
        response = llm_service.generate_response(prompt)
        return {"answer": response, "sources": sources}


rag_service = RAGService()
