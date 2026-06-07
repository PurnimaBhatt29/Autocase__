"""
EvaluationService — orchestrates RAGAS + Retrieval metrics for AutoCase.

Usage (standalone, no server needed):
    python run_evaluation.py

Architecture:
  - Calls the existing rag_service.retrieve_context() to get real retrieval results
  - Calls the existing llm_service for RAGAS LLM-based scoring
  - All metric computation is in the metrics/ sub-package
  - Results are saved to eval_results/ as JSON + CSV
"""

import json
import csv
import logging
import os
import sys
from datetime import datetime
from typing import List, Dict

# ── Path setup so this can be run from evaluation/ OR from backend/ ──────────
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from evaluation.metrics.ragas_metrics import compute_ragas_scores
from evaluation.metrics.retrieval_metrics import (
    compute_retrieval_metrics,
    reciprocal_rank,
    recall_at_k,
)

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "eval_results")
os.makedirs(RESULTS_DIR, exist_ok=True)


class EvaluationService:
    """
    Runs the full evaluation pipeline:
      1. Retrieve context for each query using the real RAG pipeline
      2. Generate an answer using the real LLM
      3. Score with RAGAS metrics (faithfulness, relevance, precision, recall)
      4. Score retrieval with MRR, Recall@K, Precision@K, HitRate@K
      5. Save per-query results + aggregate summary to JSON + CSV
    """

    def __init__(self):
        # Import lazily so the module is usable even if GPU/model isn't loaded yet
        from services.rag_service import rag_service
        from services.llm_service import llm_service
        from rag.embeddings.embedding_service import embedding_service
        from rag.retrieval.vector_store import vector_store

        self.rag_service       = rag_service
        self.llm_service       = llm_service
        self.embedding_service = embedding_service
        self.vector_store      = vector_store

    # ──────────────────────────────────────────────────────────────────────────
    # Core evaluation logic
    # ──────────────────────────────────────────────────────────────────────────

    def _build_relevant_ids(self, retrieved_docs: List[str], keywords: List[str]) -> List[str]:
        """
        Since we don't have explicit doc IDs in the evaluation dataset, we use
        keyword matching to decide which retrieved chunks are "relevant".

        A chunk is marked relevant if it contains at least one keyword
        (case-insensitive).
        """
        relevant = []
        for i, doc in enumerate(retrieved_docs):
            doc_lower = doc.lower()
            if any(kw.lower() in doc_lower for kw in keywords):
                relevant.append(str(i))
        return relevant

    def _retrieved_ids(self, retrieved_docs: List[str]) -> List[str]:
        """Return positional IDs for retrieved docs."""
        return [str(i) for i in range(len(retrieved_docs))]

    def evaluate_single(self, sample: Dict, top_k: int = 5) -> Dict:
        """
        Run full evaluation for one QA sample.

        Returns a dict with all metric scores + inputs.
        """
        query    = sample["query"]
        gt       = sample["ground_truth"]
        keywords = sample["relevant_keywords"]

        logger.info(f"\n{'─'*60}")
        logger.info(f"Evaluating [{sample['id']}]: {query[:80]}")

        # ── Step 1: Retrieve context ──────────────────────────────────────
        logger.info("  Step 1/3  Retrieving context from RAG pipeline...")
        context_str, metadatas = self.rag_service.retrieve_context(query, top_k=top_k)
        retrieved_docs = context_str.split("\n\n---\n\n") if context_str.strip() else []
        logger.info(f"  Retrieved {len(retrieved_docs)} chunks")

        # ── Step 2: Generate answer ───────────────────────────────────────
        logger.info("  Step 2/3  Generating LLM answer...")
        from rag.prompts.prompt_templates import LEGAL_QUERY_PROMPT
        if context_str.strip():
            answer = self.llm_service.generate_with_context(
                query=query,
                context=context_str,
                prompt_template=LEGAL_QUERY_PROMPT,
            )
        else:
            fallback = (
                "You are an expert Indian legal assistant. Answer using your knowledge.\n\n"
                f"Query: {query}"
            )
            answer = self.llm_service.generate_response(fallback)

        # ── Step 3a: RAGAS scores ─────────────────────────────────────────
        logger.info("  Step 3/3  Computing RAGAS metrics (4 LLM calls)...")
        ragas = compute_ragas_scores(
            question=query,
            answer=answer,
            contexts=retrieved_docs,
            ground_truth=gt,
            llm_service=self.llm_service,
        )

        # ── Step 3b: Retrieval metrics ────────────────────────────────────
        all_ids      = self._retrieved_ids(retrieved_docs)
        relevant_ids = self._build_relevant_ids(retrieved_docs, keywords)

        rr     = reciprocal_rank(all_ids, relevant_ids)
        r1     = recall_at_k(all_ids, relevant_ids, k=1)
        r3     = recall_at_k(all_ids, relevant_ids, k=3)
        r5     = recall_at_k(all_ids, relevant_ids, k=5)

        result = {
            # ── Identifiers ──────────────────────────────────────────────
            "id":               sample["id"],
            "category":         sample.get("category", ""),
            "query":            query,
            "answer_preview":   answer[:300] + "..." if len(answer) > 300 else answer,
            "chunks_retrieved": len(retrieved_docs),
            "relevant_chunks":  len(relevant_ids),
            # ── RAGAS ─────────────────────────────────────────────────────
            **ragas,
            # ── Retrieval ─────────────────────────────────────────────────
            "mrr":              round(rr,  4),
            "recall@1":         round(r1,  4),
            "recall@3":         round(r3,  4),
            "recall@5":         round(r5,  4),
        }

        logger.info(
            f"  ✓  RAGAS={ragas['ragas_score']:.3f}  "
            f"Faith={ragas['faithfulness']:.3f}  "
            f"Rel={ragas['answer_relevance']:.3f}  "
            f"CP={ragas['context_precision']:.3f}  "
            f"CR={ragas['context_recall']:.3f}  "
            f"MRR={rr:.3f}  "
            f"R@5={r5:.3f}"
        )
        return result

    def evaluate_dataset(self, dataset: List[Dict], top_k: int = 5) -> Dict:
        """
        Evaluate all samples in the dataset and return a full report.
        """
        per_query_results = []
        for sample in dataset:
            try:
                res = self.evaluate_single(sample, top_k=top_k)
                per_query_results.append(res)
            except Exception as e:
                logger.error(f"Error evaluating [{sample['id']}]: {e}", exc_info=True)

        aggregate = self._aggregate(per_query_results)
        report = {
            "metadata": {
                "timestamp":      datetime.utcnow().isoformat() + "Z",
                "total_queries":  len(per_query_results),
                "top_k":          top_k,
            },
            "aggregate": aggregate,
            "per_query":  per_query_results,
        }
        return report

    # ──────────────────────────────────────────────────────────────────────────
    # Aggregation
    # ──────────────────────────────────────────────────────────────────────────

    def _aggregate(self, results: List[Dict]) -> Dict:
        """Compute mean of every numeric metric across all queries."""
        if not results:
            return {}

        numeric_keys = [
            "faithfulness", "answer_relevance", "context_precision",
            "context_recall", "ragas_score",
            "mrr", "recall@1", "recall@3", "recall@5",
        ]

        agg = {}
        for key in numeric_keys:
            values = [r[key] for r in results if key in r and isinstance(r[key], (int, float))]
            agg[f"mean_{key}"] = round(sum(values) / len(values), 4) if values else 0.0

        # Per-category breakdown
        categories = {}
        for r in results:
            cat = r.get("category", "other")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(r)

        category_agg = {}
        for cat, cat_results in categories.items():
            cat_agg = {}
            for key in numeric_keys:
                values = [r[key] for r in cat_results if key in r and isinstance(r[key], (int, float))]
                cat_agg[f"mean_{key}"] = round(sum(values) / len(values), 4) if values else 0.0
            category_agg[cat] = cat_agg

        agg["by_category"] = category_agg
        return agg

    # ──────────────────────────────────────────────────────────────────────────
    # Persistence
    # ──────────────────────────────────────────────────────────────────────────

    def save_report(self, report: Dict) -> Dict[str, str]:
        """
        Save report as JSON and CSV.
        Returns {"json": path, "csv": path}.
        """
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        json_path = os.path.join(RESULTS_DIR, f"eval_{ts}.json")
        csv_path  = os.path.join(RESULTS_DIR, f"eval_{ts}.csv")

        # JSON
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        logger.info(f"JSON report saved → {json_path}")

        # CSV (per-query rows only — aggregate is in JSON)
        if report.get("per_query"):
            fieldnames = list(report["per_query"][0].keys())
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(report["per_query"])
            logger.info(f"CSV  report saved → {csv_path}")

        return {"json": json_path, "csv": csv_path}

    def print_summary(self, report: Dict) -> None:
        """Pretty-print the aggregate results to the console."""
        agg = report.get("aggregate", {})
        meta = report.get("metadata", {})

        print("\n" + "═" * 65)
        print("  AutoCase RAG Evaluation Report")
        print("═" * 65)
        print(f"  Timestamp    : {meta.get('timestamp', 'N/A')}")
        print(f"  Queries      : {meta.get('total_queries', 0)}")
        print(f"  Top-K        : {meta.get('top_k', 5)}")
        print("─" * 65)
        print("  RAGAS METRICS")
        print(f"    Faithfulness       : {agg.get('mean_faithfulness',      0):.4f}")
        print(f"    Answer Relevance   : {agg.get('mean_answer_relevance',  0):.4f}")
        print(f"    Context Precision  : {agg.get('mean_context_precision', 0):.4f}")
        print(f"    Context Recall     : {agg.get('mean_context_recall',    0):.4f}")
        print(f"    ── RAGAS Score ──  : {agg.get('mean_ragas_score',       0):.4f}")
        print("─" * 65)
        print("  RETRIEVAL METRICS")
        print(f"    MRR                : {agg.get('mean_mrr',       0):.4f}")
        print(f"    Recall@1           : {agg.get('mean_recall@1',  0):.4f}")
        print(f"    Recall@3           : {agg.get('mean_recall@3',  0):.4f}")
        print(f"    Recall@5           : {agg.get('mean_recall@5',  0):.4f}")
        print("─" * 65)

        # Per-category
        by_cat = agg.get("by_category", {})
        if by_cat:
            print("  BY CATEGORY  (RAGAS score / MRR)")
            for cat, scores in by_cat.items():
                print(
                    f"    {cat:<20} RAGAS={scores.get('mean_ragas_score', 0):.3f}  "
                    f"MRR={scores.get('mean_mrr', 0):.3f}"
                )
        print("═" * 65 + "\n")


# Singleton — usable if imported directly
evaluation_service = EvaluationService()
