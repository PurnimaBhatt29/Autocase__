"""
Unit tests for retrieval_metrics.py — no LLM / backend needed.
Run: python -m evaluation.test_metrics_unit
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evaluation.metrics.retrieval_metrics import (
    reciprocal_rank,
    recall_at_k,
    precision_at_k,
    hit_rate_at_k,
    mean_reciprocal_rank,
    mean_recall_at_k,
    compute_retrieval_metrics,
)

PASS = "✅ PASS"
FAIL = "❌ FAIL"

def check(name, got, expected, tol=1e-6):
    ok = abs(got - expected) < tol
    print(f"  {PASS if ok else FAIL}  {name}: got={got:.4f}  expected={expected:.4f}")
    return ok


def run_tests():
    all_ok = True
    print("\n── Reciprocal Rank ──────────────────────────────────")
    all_ok &= check("first hit at rank 1",  reciprocal_rank(["a","b","c"], ["a"]),       1.0)
    all_ok &= check("first hit at rank 2",  reciprocal_rank(["x","a","b"], ["a"]),       0.5)
    all_ok &= check("first hit at rank 3",  reciprocal_rank(["x","y","a"], ["a"]),       1/3)
    all_ok &= check("no hit",               reciprocal_rank(["x","y","z"], ["a"]),       0.0)
    all_ok &= check("multiple relevant",    reciprocal_rank(["x","a","b"], ["a","b"]),   0.5)

    print("\n── Recall@K ─────────────────────────────────────────")
    all_ok &= check("R@1 hit",   recall_at_k(["a","b","c"], ["a"],      k=1),  1.0)
    all_ok &= check("R@1 miss",  recall_at_k(["x","a","c"], ["a"],      k=1),  0.0)
    all_ok &= check("R@3 full",  recall_at_k(["a","b","c"], ["a","b"],  k=3),  1.0)
    all_ok &= check("R@3 half",  recall_at_k(["a","x","c"], ["a","b"],  k=3),  0.5)
    all_ok &= check("empty rel", recall_at_k(["a","b","c"], [],          k=3),  0.0)

    print("\n── Precision@K ──────────────────────────────────────")
    all_ok &= check("P@3 2/3",   precision_at_k(["a","b","x"], ["a","b","c"], k=3), 2/3)
    all_ok &= check("P@1 0",     precision_at_k(["x","a","b"], ["a"],         k=1), 0.0)
    all_ok &= check("P@1 1",     precision_at_k(["a","x","b"], ["a"],         k=1), 1.0)

    print("\n── Hit Rate@K ───────────────────────────────────────")
    all_ok &= check("hit@3 yes", hit_rate_at_k(["x","a","b"], ["a"], k=3), 1.0)
    all_ok &= check("hit@1 no",  hit_rate_at_k(["x","a","b"], ["a"], k=1), 0.0)

    print("\n── MRR ──────────────────────────────────────────────")
    all_ok &= check(
        "MRR basic",
        mean_reciprocal_rank(
            [["a","b","c"], ["x","a","b"], ["x","y","z"]],
            [["a"],         ["a"],         ["a"]],
        ),
        (1.0 + 0.5 + 0.0) / 3,
    )

    print("\n── compute_retrieval_metrics ────────────────────────")
    result = compute_retrieval_metrics(
        all_retrieved=[["a","b","c","d","e"]],
        all_relevant=[["a","c"]],
        k_values=[1, 3, 5],
    )
    all_ok &= check("mrr",       result["mrr"],        1.0)
    all_ok &= check("recall@1",  result["recall@1"],   0.5)
    all_ok &= check("recall@3",  result["recall@3"],   1.0)
    all_ok &= check("recall@5",  result["recall@5"],   1.0)
    all_ok &= check("prec@3",    result["precision@3"], 2/3)

    print("\n" + ("═"*45))
    print(f"  {'All tests passed ✅' if all_ok else 'Some tests FAILED ❌'}")
    print("═"*45 + "\n")
    return all_ok


if __name__ == "__main__":
    ok = run_tests()
    sys.exit(0 if ok else 1)
