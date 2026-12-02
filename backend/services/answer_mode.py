"""Audience-specific presentation rules for source-grounded answers.

These rules deliberately control explanation depth and terminology only. They
must never relax the retrieval, citation, or verification rules in the prompt
that uses them.
"""

from __future__ import annotations

from typing import Final


DEFAULT_ANSWER_MODE: Final[str] = "student"
ANSWER_MODES: Final[set[str]] = {"student", "advocate", "client"}


def normalise_answer_mode(answer_mode: str | None) -> str:
    """Return a supported mode while keeping older API clients working."""
    candidate = (answer_mode or DEFAULT_ANSWER_MODE).strip().lower()
    return candidate if candidate in ANSWER_MODES else DEFAULT_ANSWER_MODE


def answer_mode_guidance(answer_mode: str | None) -> str:
    """Return presentation-only instructions appended after source rules."""
    mode = normalise_answer_mode(answer_mode)
    common = """
Answer-mode safeguard:
- This mode changes only explanation style. Do not add, omit, reinterpret, or infer legal facts.
- Keep every existing source-citation and unsupported-information rule in force.
- Do not give personalised legal advice or predict a reader's outcome.
""".strip()
    instructions = {
        "student": """Audience: law student.
Explain legal terms when first used, use clear headings and short study-friendly bullets, and finish with a concise "Key takeaway" when the sources support one. Keep citations with the supporting claim.""",
        "advocate": """Audience: advocate.
Use precise legal terminology and a concise professional structure. Prioritise procedural posture, issues, parties' submissions, provisions, holding or ratio where the excerpts support them, and precedent value. Do not call an assertion a ratio unless the excerpts support that characterisation.""",
        "client": """Audience: client or non-lawyer.
Use plain language, define unavoidable legal terms in parentheses, and focus on what the verified decision or provision means in practical terms. Clearly distinguish the court's verified decision from general background, include a brief "What this does not establish" section when the excerpts are limited, and state that this is legal information, not advice.""",
    }
    return f"{common}\n\n{instructions[mode]}"
