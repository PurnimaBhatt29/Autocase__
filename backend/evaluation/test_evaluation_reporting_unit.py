"""Unit tests for evaluation reporting during LLM provider failures."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evaluation.reporting import aggregate_results, generation_failed


def test_provider_errors_do_not_lower_answer_quality_averages():
    aggregate = aggregate_results([
        {
            "answer_status": "generated",
            "faithfulness": 0.9,
            "answer_relevance": 0.8,
            "context_precision": 0.5,
            "context_recall": 0.7,
            "ragas_score": 0.7,
            "mrr": 1.0,
            "recall@1": 1.0,
            "recall@3": 1.0,
            "recall@5": 1.0,
            "precision@1": 1.0,
            "precision@3": 0.6667,
            "precision@5": 0.4,
            "hit_rate@1": 1.0,
            "hit_rate@3": 1.0,
            "hit_rate@5": 1.0,
            "category": "constitutional",
        },
        {
            "answer_status": "provider_error",
            "faithfulness": None,
            "answer_relevance": None,
            "context_precision": None,
            "context_recall": None,
            "ragas_score": None,
            "mrr": 0.5,
            "recall@1": 0.0,
            "recall@3": 1.0,
            "recall@5": 1.0,
            "precision@1": 0.0,
            "precision@3": 0.3333,
            "precision@5": 0.2,
            "hit_rate@1": 0.0,
            "hit_rate@3": 1.0,
            "hit_rate@5": 1.0,
            "category": "constitutional",
        },
    ])
    assert aggregate["mean_faithfulness"] == 0.9
    assert aggregate["mean_ragas_score"] == 0.7
    assert aggregate["answer_generation_successes"] == 1
    assert aggregate["answer_generation_success_rate"] == 0.5
    assert aggregate["ragas_scored_queries"] == 1
    assert aggregate["mean_precision@3"] == 0.5
    assert aggregate["mean_hit_rate@1"] == 0.5


def test_known_provider_error_is_detected():
    assert generation_failed("Error generating response: rate limited")
    assert not generation_failed("Article 21 protects life and liberty.")


if __name__ == "__main__":
    test_provider_errors_do_not_lower_answer_quality_averages()
    test_known_provider_error_is_detected()
    print("Evaluation reporting tests passed")
