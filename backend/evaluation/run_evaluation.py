"""
AutoCase Evaluation Runner
==========================
Runs the full RAGAS + Retrieval metrics evaluation against the test dataset.

Usage:
    # From the backend folder with venv active:
    python -m evaluation.run_evaluation

    # Evaluate only one category:
    python -m evaluation.run_evaluation --category constitutional

    # Evaluate only N queries (quick smoke test):
    python -m evaluation.run_evaluation --limit 3

    # Change top-K for retrieval:
    python -m evaluation.run_evaluation --top-k 10
"""

import argparse
import logging
import os
import sys

# ── Ensure backend root is on sys.path ───────────────────────────────────────
_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from evaluation.test_dataset import EVAL_DATASET
from evaluation.evaluation_service import EvaluationService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def parse_args():
    p = argparse.ArgumentParser(description="AutoCase RAG Evaluation")
    p.add_argument("--category", type=str, default=None,
                   help="Filter by category: constitutional | landmark_cases | criminal_law")
    p.add_argument("--limit", type=int, default=None,
                   help="Run only the first N queries (useful for quick tests)")
    p.add_argument("--top-k", type=int, default=5,
                   help="Number of documents to retrieve per query (default: 5)")
    p.add_argument("--query-id", type=str, default=None,
                   help="Evaluate a single query by its ID (e.g. q01)")
    p.add_argument("--retrieval-only", action="store_true",
                   help="Measure retrieval metrics without generating LLM answers or RAGAS scores")
    return p.parse_args()


def main():
    args = parse_args()

    # ── Filter dataset ────────────────────────────────────────────────────────
    dataset = EVAL_DATASET

    if args.query_id:
        dataset = [s for s in dataset if s["id"] == args.query_id]
        if not dataset:
            print(f"❌  No query found with id={args.query_id!r}")
            sys.exit(1)

    if args.category:
        dataset = [s for s in dataset if s.get("category") == args.category]
        if not dataset:
            print(f"❌  No queries found for category={args.category!r}")
            sys.exit(1)

    if args.limit:
        dataset = dataset[: args.limit]

    mode = "retrieval-only" if args.retrieval_only else "full"
    logger.info(f"Starting {mode} evaluation: {len(dataset)} queries, top_k={args.top_k}")

    # ── Run evaluation ────────────────────────────────────────────────────────
    svc = EvaluationService()
    if args.retrieval_only:
        report = svc.evaluate_retrieval_only(dataset, top_k=args.top_k)
    else:
        report = svc.evaluate_dataset(dataset, top_k=args.top_k)

    # ── Print summary ─────────────────────────────────────────────────────────
    svc.print_summary(report)

    # ── Save to disk ──────────────────────────────────────────────────────────
    paths = svc.save_report(report)
    print(f"📄  Full JSON report : {paths['json']}")
    print(f"📊  CSV  report      : {paths['csv']}")


if __name__ == "__main__":
    main()
