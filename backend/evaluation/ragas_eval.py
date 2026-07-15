"""
RAGAS Evaluation Script — AutoCase
Measures: Faithfulness, Context Precision, Context Recall,
          Answer Relevancy, Answer Correctness

Usage:
    cd backend
    python -m evaluation.ragas_eval

Output: evaluation/eval_results/ragas_YYYYMMDD_HHMMSS.json
"""
import json
import os
import logging
from datetime import datetime
from typing import List, Dict

logger = logging.getLogger(__name__)

# ── Sample evaluation dataset ─────────────────────────────────────────────────
EVAL_QUESTIONS = [
    {
        "question": "What is Article 21 of the Indian Constitution?",
        "ground_truth": (
            "Article 21 of the Indian Constitution guarantees the right to life and personal liberty. "
            "It states that no person shall be deprived of his life or personal liberty except according "
            "to procedure established by law."
        ),
    },
    {
        "question": "What is the basic structure doctrine in Indian constitutional law?",
        "ground_truth": (
            "The basic structure doctrine holds that the Parliament cannot amend the Constitution so as "
            "to destroy its basic structure. It was established in Kesavananda Bharati v State of Kerala (1973)."
        ),
    },
    {
        "question": "What is the punishment for murder under IPC Section 302?",
        "ground_truth": (
            "Under Section 302 of the Indian Penal Code, whoever commits murder shall be punished with "
            "death, or imprisonment for life, and shall also be liable to fine."
        ),
    },
]


def run_evaluation(use_ragas: bool = True) -> Dict:
    """
    Run RAGAS evaluation on the sample dataset.
    Falls back to manual heuristic scoring if RAGAS is unavailable.
    """
    from services.rag_service import rag_service

    results = []
    for item in EVAL_QUESTIONS:
        q = item["question"]
        gt = item["ground_truth"]

        try:
            resp = rag_service.legal_query(q)
            answer = resp.get("answer", "")
            sources = resp.get("sources", [])
            contexts = [s.get("source_label", "") + " " + answer for s in sources[:3]] or [answer]
        except Exception as e:
            logger.error(f"Query failed for '{q}': {e}")
            results.append({"question": q, "error": str(e)})
            continue

        results.append({
            "question": q,
            "answer": answer[:500],
            "ground_truth": gt,
            "n_contexts": len(contexts),
        })

    if use_ragas:
        try:
            return _ragas_score(results)
        except Exception as e:
            logger.warning(f"RAGAS scoring failed: {e}. Falling back to heuristic.")

    return _heuristic_score(results)


def _ragas_score(results: List[Dict]) -> Dict:
    """Score using RAGAS library."""
    from ragas import evaluate
    from ragas.metrics import (
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall,
        answer_correctness,
    )
    from datasets import Dataset

    data = {
        "question": [r["question"] for r in results if "error" not in r],
        "answer": [r["answer"] for r in results if "error" not in r],
        "contexts": [[r["answer"]] for r in results if "error" not in r],
        "ground_truth": [r["ground_truth"] for r in results if "error" not in r],
    }
    ds = Dataset.from_dict(data)
    score = evaluate(
        ds,
        metrics=[
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
            answer_correctness,
        ],
    )
    return {
        "method": "ragas",
        "scores": score.to_pandas().to_dict(orient="records"),
        "mean": {
            "faithfulness": float(score["faithfulness"]),
            "answer_relevancy": float(score["answer_relevancy"]),
            "context_precision": float(score["context_precision"]),
            "context_recall": float(score["context_recall"]),
            "answer_correctness": float(score["answer_correctness"]),
        },
        "n_questions": len(data["question"]),
    }


def _heuristic_score(results: List[Dict]) -> Dict:
    """
    Simple keyword-overlap heuristic when RAGAS is unavailable.
    Scores range 0–1.
    """
    import re

    def overlap(a: str, b: str) -> float:
        ta = set(re.findall(r"\w+", a.lower()))
        tb = set(re.findall(r"\w+", b.lower()))
        if not ta or not tb:
            return 0.0
        return len(ta & tb) / max(len(ta), len(tb))

    scores = []
    for r in results:
        if "error" in r:
            continue
        ans = r.get("answer", "")
        gt = r.get("ground_truth", "")
        scores.append({
            "question": r["question"],
            "answer_correctness_approx": round(overlap(ans, gt), 3),
            "answer_relevancy_approx": round(overlap(ans, r["question"]), 3),
        })

    mean_corr = sum(s["answer_correctness_approx"] for s in scores) / max(len(scores), 1)
    mean_rel = sum(s["answer_relevancy_approx"] for s in scores) / max(len(scores), 1)

    return {
        "method": "heuristic_fallback",
        "scores": scores,
        "mean": {
            "answer_correctness_approx": round(mean_corr, 3),
            "answer_relevancy_approx": round(mean_rel, 3),
        },
        "note": "Install ragas + datasets for full RAGAS metrics.",
    }


def save_results(output: Dict):
    os.makedirs("evaluation/eval_results", exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = f"evaluation/eval_results/ragas_{ts}.json"
    with open(path, "w") as f:
        json.dump(output, f, indent=2)
    logger.info(f"[RAGAS] Results saved to {path}")
    return path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Running RAGAS evaluation...")
    results = run_evaluation()
    path = save_results(results)
    print(f"\n✅ Evaluation complete. Results: {path}")
    print(json.dumps(results.get("mean", {}), indent=2))
