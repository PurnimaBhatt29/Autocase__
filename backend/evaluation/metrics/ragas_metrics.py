"""
RAGAS-style metrics — implemented without the ragas library.

Uses the project's existing LLM (Groq / Gemini) to score:
  • Faithfulness           — is the answer grounded in the context?
  • Answer Relevance       — does the answer address the question?
  • Context Precision      — are retrieved chunks actually useful?
  • Context Recall         — does the context cover the ground-truth answer?

Each metric returns a float in [0, 1].

Design:
  - All LLM calls go through the existing llm_service — no new API keys needed.
  - Each scorer uses a structured prompt that asks the LLM to return a JSON score.
  - JSON parsing is done with a fallback regex in case the LLM wraps the JSON.
"""

import json
import re
import logging
from typing import List

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _parse_score(llm_output: str, key: str = "score") -> float:
    """
    Extract a numeric score from an LLM response.
    Tries JSON first, falls back to regex.
    Returns -1.0 on failure (caller should handle).
    """
    # Strip markdown code fences if present
    clean = re.sub(r"```(?:json)?", "", llm_output).strip().strip("`").strip()

    # Try full JSON parse
    try:
        obj = json.loads(clean)
        val = obj.get(key, obj.get("score", -1))
        return float(val)
    except (json.JSONDecodeError, TypeError, ValueError):
        pass

    # Fallback: regex for "score": 0.85 or "score":0.85
    match = re.search(rf'"{key}"\s*:\s*([0-9]*\.?[0-9]+)', llm_output)
    if match:
        return float(match.group(1))

    # Last resort: first float in [0,1] in the output
    floats = re.findall(r'\b(0\.\d+|1\.0+|[01])\b', llm_output)
    if floats:
        return float(floats[0])

    return -1.0


def _safe_score(raw: float, metric_name: str) -> float:
    """Clamp to [0,1] and log a warning if the LLM returned garbage."""
    if raw < 0:
        logger.warning(f"[RAGAS] Could not parse {metric_name} score — defaulting to 0.0")
        return 0.0
    return max(0.0, min(1.0, raw))


# ──────────────────────────────────────────────────────────────────────────────
# Individual scorers
# ──────────────────────────────────────────────────────────────────────────────

def faithfulness_score(
    answer: str,
    context: str,
    llm_service,
) -> float:
    """
    Faithfulness measures whether every claim in the answer can be directly
    inferred from the retrieved context.

    Score = supported_claims / total_claims  (approximated by LLM)
    """
    prompt = f"""You are an evaluator. Your task is to score how faithful an AI-generated answer is to the provided context.

CONTEXT:
{context[:3000]}

ANSWER:
{answer[:2000]}

Instructions:
1. Identify every factual claim made in the ANSWER.
2. Check whether each claim is supported by the CONTEXT.
3. Compute: faithfulness = supported_claims / total_claims.
4. Return ONLY a JSON object in this exact format (no other text):
{{"score": <float between 0 and 1>, "reasoning": "<one sentence>"}}

Example: {{"score": 0.85, "reasoning": "Most claims are directly supported by the context."}}"""

    response = llm_service.generate_response(prompt)
    raw = _parse_score(response, "score")
    return _safe_score(raw, "faithfulness")


def answer_relevance_score(
    question: str,
    answer: str,
    llm_service,
) -> float:
    """
    Answer Relevance measures how well the answer addresses the question.
    A high score means the answer is directly relevant and complete.
    A low score means the answer is off-topic or incomplete.
    """
    prompt = f"""You are an evaluator. Score how relevant and complete the AI answer is for the given question.

QUESTION:
{question}

ANSWER:
{answer[:2000]}

Scoring guide:
- 1.0 : The answer directly and completely addresses the question.
- 0.7 : Mostly relevant but misses some aspects.
- 0.4 : Partially answers the question.
- 0.1 : Mostly irrelevant or off-topic.
- 0.0 : Completely irrelevant.

Return ONLY a JSON object (no other text):
{{"score": <float between 0 and 1>, "reasoning": "<one sentence>"}}"""

    response = llm_service.generate_response(prompt)
    raw = _parse_score(response, "score")
    return _safe_score(raw, "answer_relevance")


def context_precision_score(
    question: str,
    contexts: List[str],
    llm_service,
) -> float:
    """
    Context Precision measures what fraction of the retrieved chunks are
    actually relevant to the question (signal-to-noise in retrieval).

    Score = relevant_chunks / total_chunks
    """
    if not contexts:
        return 0.0

    chunk_list = "\n\n".join(
        f"[Chunk {i+1}]: {c[:500]}" for i, c in enumerate(contexts)
    )

    prompt = f"""You are an evaluator. For each retrieved chunk below, decide whether it is relevant to answering the question.

QUESTION:
{question}

RETRIEVED CHUNKS:
{chunk_list}

For each chunk, judge: is this chunk useful for answering the question? (yes/no)
Then compute: context_precision = number_of_relevant_chunks / total_chunks

Return ONLY a JSON object (no other text):
{{"score": <float between 0 and 1>, "relevant_chunks": <int>, "total_chunks": {len(contexts)}, "reasoning": "<one sentence>"}}"""

    response = llm_service.generate_response(prompt)
    raw = _parse_score(response, "score")
    return _safe_score(raw, "context_precision")


def context_recall_score(
    question: str,
    ground_truth_answer: str,
    contexts: List[str],
    llm_service,
) -> float:
    """
    Context Recall measures how much of the ground-truth answer is covered
    by the retrieved context.

    Score = claims_in_ground_truth_supported_by_context / total_claims_in_ground_truth
    """
    if not contexts or not ground_truth_answer:
        return 0.0

    combined_context = "\n\n---\n\n".join(c[:600] for c in contexts)

    prompt = f"""You are an evaluator. Score how well the retrieved context supports the ground-truth answer.

QUESTION:
{question}

GROUND-TRUTH ANSWER:
{ground_truth_answer[:1500]}

RETRIEVED CONTEXT:
{combined_context[:3000]}

Instructions:
1. Break the GROUND-TRUTH ANSWER into individual factual claims.
2. For each claim, check if it is supported by the RETRIEVED CONTEXT.
3. Compute: context_recall = supported_claims / total_claims.

Return ONLY a JSON object (no other text):
{{"score": <float between 0 and 1>, "reasoning": "<one sentence>"}}"""

    response = llm_service.generate_response(prompt)
    raw = _parse_score(response, "score")
    return _safe_score(raw, "context_recall")


# ──────────────────────────────────────────────────────────────────────────────
# Convenience: compute all RAGAS metrics in one call
# ──────────────────────────────────────────────────────────────────────────────

def compute_ragas_scores(
    question: str,
    answer: str,
    contexts: List[str],
    ground_truth: str,
    llm_service,
) -> dict:
    """
    Compute all four RAGAS-style metrics for a single QA sample.

    Args:
        question      : the user query
        answer        : the LLM-generated answer
        contexts      : list of retrieved text chunks
        ground_truth  : the expected / reference answer
        llm_service   : the existing LLMService instance

    Returns:
        {
            "faithfulness":      float,
            "answer_relevance":  float,
            "context_precision": float,
            "context_recall":    float,
            "ragas_score":       float  (harmonic mean of all four)
        }
    """
    logger.info("[RAGAS] Computing faithfulness...")
    faith  = faithfulness_score(answer, "\n\n".join(contexts), llm_service)

    logger.info("[RAGAS] Computing answer relevance...")
    rel    = answer_relevance_score(question, answer, llm_service)

    logger.info("[RAGAS] Computing context precision...")
    cp     = context_precision_score(question, contexts, llm_service)

    logger.info("[RAGAS] Computing context recall...")
    cr     = context_recall_score(question, ground_truth, contexts, llm_service)

    # RAGAS aggregate score = harmonic mean of the four components
    scores = [faith, rel, cp, cr]
    non_zero = [s for s in scores if s > 0]
    if non_zero:
        ragas = len(non_zero) / sum(1.0 / s for s in non_zero)
    else:
        ragas = 0.0

    return {
        "faithfulness":      round(faith, 4),
        "answer_relevance":  round(rel,   4),
        "context_precision": round(cp,    4),
        "context_recall":    round(cr,    4),
        "ragas_score":       round(ragas, 4),
    }
