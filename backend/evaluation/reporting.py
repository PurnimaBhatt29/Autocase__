"""Dependency-free helpers for honest RAG evaluation reporting."""

from typing import Dict, List


NUMERIC_METRIC_KEYS = (
    "faithfulness",
    "answer_relevance",
    "context_precision",
    "context_recall",
    "ragas_score",
    "mrr",
    "recall@1",
    "recall@3",
    "recall@5",
    "precision@1",
    "precision@3",
    "precision@5",
    "hit_rate@1",
    "hit_rate@3",
    "hit_rate@5",
)


def generation_failed(answer: str) -> bool:
    """Return whether the response is a known answer-provider failure."""
    if not answer or not answer.strip():
        return True
    lowered = answer.strip().lower()
    return (
        lowered.startswith("error generating response:")
        or lowered.startswith("error: no llm configured")
    )


def _mean(results: List[Dict], key: str) -> float:
    values = [
        result[key]
        for result in results
        if key in result and isinstance(result[key], (int, float))
    ]
    return round(sum(values) / len(values), 4) if values else 0.0


def aggregate_results(results: List[Dict]) -> Dict:
    """Aggregate scores while keeping provider availability visible.

    RAGAS fields may be ``None`` for a provider error. They are excluded from
    quality means; retrieval fields are still included because retrieval ran.
    """
    if not results:
        return {}

    aggregate = {
        f"mean_{key}": _mean(results, key)
        for key in NUMERIC_METRIC_KEYS
    }
    generation_successes = sum(
        1 for result in results if result.get("answer_status") == "generated"
    )
    aggregate["answer_generation_successes"] = generation_successes
    aggregate["answer_generation_success_rate"] = round(
        generation_successes / len(results), 4
    )
    aggregate["ragas_scored_queries"] = sum(
        1
        for result in results
        if isinstance(result.get("ragas_score"), (int, float))
    )

    categories: Dict[str, List[Dict]] = {}
    for result in results:
        categories.setdefault(result.get("category", "other"), []).append(result)

    aggregate["by_category"] = {
        category: {
            f"mean_{key}": _mean(category_results, key)
            for key in NUMERIC_METRIC_KEYS
        }
        for category, category_results in categories.items()
    }
    return aggregate
