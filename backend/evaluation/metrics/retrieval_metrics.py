"""
Retrieval Metrics — pure math, zero extra dependencies.

Metrics implemented:
  • Mean Reciprocal Rank (MRR)
  • Recall@K
  • Precision@K
  • Hit Rate@K  (binary: did any relevant doc appear in top-K?)
"""

from typing import List


# ──────────────────────────────────────────────────────────────────────────────
# Per-query helpers
# ──────────────────────────────────────────────────────────────────────────────

def reciprocal_rank(retrieved_ids: List[str], relevant_ids: List[str]) -> float:
    """
    Return the reciprocal of the rank of the first relevant document.
    Returns 0.0 if no relevant document is found in retrieved_ids.

    Args:
        retrieved_ids : ordered list of retrieved document identifiers
        relevant_ids  : set of ground-truth relevant document identifiers
    """
    relevant_set = set(relevant_ids)
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_set:
            return 1.0 / rank
    return 0.0


def recall_at_k(retrieved_ids: List[str], relevant_ids: List[str], k: int) -> float:
    """
    Recall@K = |relevant ∩ top-K retrieved| / |relevant|

    Returns 0.0 if relevant_ids is empty.
    """
    if not relevant_ids:
        return 0.0
    top_k = set(retrieved_ids[:k])
    relevant_set = set(relevant_ids)
    return len(top_k & relevant_set) / len(relevant_set)


def precision_at_k(retrieved_ids: List[str], relevant_ids: List[str], k: int) -> float:
    """
    Precision@K = |relevant ∩ top-K retrieved| / K

    Returns 0.0 if k == 0.
    """
    if k == 0:
        return 0.0
    top_k = set(retrieved_ids[:k])
    relevant_set = set(relevant_ids)
    return len(top_k & relevant_set) / k


def hit_rate_at_k(retrieved_ids: List[str], relevant_ids: List[str], k: int) -> float:
    """
    Hit Rate@K = 1 if at least one relevant doc is in top-K, else 0.
    """
    top_k = set(retrieved_ids[:k])
    relevant_set = set(relevant_ids)
    return 1.0 if top_k & relevant_set else 0.0


# ──────────────────────────────────────────────────────────────────────────────
# Corpus-level aggregators
# ──────────────────────────────────────────────────────────────────────────────

def mean_reciprocal_rank(
    all_retrieved: List[List[str]],
    all_relevant:  List[List[str]],
) -> float:
    """
    MRR = (1/|Q|) * Σ RR(q)

    Args:
        all_retrieved : list of per-query retrieved ID lists (ordered)
        all_relevant  : list of per-query ground-truth ID lists
    Returns:
        float in [0, 1]
    """
    if not all_retrieved:
        return 0.0
    rr_scores = [
        reciprocal_rank(retrieved, relevant)
        for retrieved, relevant in zip(all_retrieved, all_relevant)
    ]
    return sum(rr_scores) / len(rr_scores)


def mean_recall_at_k(
    all_retrieved: List[List[str]],
    all_relevant:  List[List[str]],
    k: int,
) -> float:
    """Average Recall@K across all queries."""
    if not all_retrieved:
        return 0.0
    scores = [
        recall_at_k(r, rel, k)
        for r, rel in zip(all_retrieved, all_relevant)
    ]
    return sum(scores) / len(scores)


def mean_precision_at_k(
    all_retrieved: List[List[str]],
    all_relevant:  List[List[str]],
    k: int,
) -> float:
    """Average Precision@K across all queries."""
    if not all_retrieved:
        return 0.0
    scores = [
        precision_at_k(r, rel, k)
        for r, rel in zip(all_retrieved, all_relevant)
    ]
    return sum(scores) / len(scores)


def mean_hit_rate_at_k(
    all_retrieved: List[List[str]],
    all_relevant:  List[List[str]],
    k: int,
) -> float:
    """Average Hit Rate@K across all queries."""
    if not all_retrieved:
        return 0.0
    scores = [
        hit_rate_at_k(r, rel, k)
        for r, rel in zip(all_retrieved, all_relevant)
    ]
    return sum(scores) / len(scores)


# ──────────────────────────────────────────────────────────────────────────────
# Convenience: compute everything at once
# ──────────────────────────────────────────────────────────────────────────────

def compute_retrieval_metrics(
    all_retrieved: List[List[str]],
    all_relevant:  List[List[str]],
    k_values: List[int] = (1, 3, 5),
) -> dict:
    """
    Compute MRR + Recall@K + Precision@K + HitRate@K for multiple K values.

    Returns a flat dict, e.g.:
    {
        "mrr": 0.72,
        "recall@1": 0.40, "recall@3": 0.65, "recall@5": 0.78,
        "precision@1": 0.40, ...
        "hit_rate@1": 0.55, ...
    }
    """
    results = {
        "mrr": mean_reciprocal_rank(all_retrieved, all_relevant),
    }
    for k in k_values:
        results[f"recall@{k}"]    = mean_recall_at_k(all_retrieved, all_relevant, k)
        results[f"precision@{k}"] = mean_precision_at_k(all_retrieved, all_relevant, k)
        results[f"hit_rate@{k}"]  = mean_hit_rate_at_k(all_retrieved, all_relevant, k)
    return results
