from __future__ import annotations

import re
from typing import Any


NEGATION_TERMS = {
    "no", "not", "never", "neither", "nor", "without", "cannot", "can't",
    "doesn't", "isn't", "aren't", "wasn't", "weren't", "won't", "don't",
}
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "for",
    "from", "has", "have", "how", "in", "into", "is", "it", "of", "on", "or",
    "that", "the", "their", "this", "to", "was", "were", "what", "when",
    "which", "with", "would", "could", "should",
}


class ContradictionAgent:
    """
    Deterministic first-pass claim comparison.

    This agent surfaces lexical signals for human review. It never declares
    a factual contradiction from word overlap or polarity alone.
    """

    def __init__(self):
        self.name = "TAS Contradiction Agent"
        self.status = "ready"

    @staticmethod
    def _tokens(value: str) -> set[str]:
        return {
            token for token in re.findall(r"[a-z0-9]+", value.casefold())
            if len(token) > 1 and token not in STOP_WORDS
            and token not in NEGATION_TERMS
        }

    async def compare_claims(self, claim_a: str, claim_b: str) -> dict[str, Any]:
        claim_a = (claim_a or "").strip()
        claim_b = (claim_b or "").strip()

        if not claim_a or not claim_b:
            raise ValueError("Both claims are required.")

        if claim_a.casefold() == claim_b.casefold():
            comparison = "identical"
            signal = "identical_text"
            explanation = "Both claims contain identical text."
            shared_terms = sorted(self._tokens(claim_a))
        else:
            terms_a = self._tokens(claim_a)
            terms_b = self._tokens(claim_b)
            shared_terms = sorted(terms_a & terms_b)
            words_a = set(re.findall(r"[a-z']+", claim_a.casefold()))
            words_b = set(re.findall(r"[a-z']+", claim_b.casefold()))
            negation_a = bool(words_a & NEGATION_TERMS)
            negation_b = bool(words_b & NEGATION_TERMS)
            numbers_a = set(re.findall(r"(?<![a-z])\d+(?:\.\d+)?", claim_a.casefold()))
            numbers_b = set(re.findall(r"(?<![a-z])\d+(?:\.\d+)?", claim_b.casefold()))

            comparison = "requires_review"
            if len(shared_terms) >= 2 and negation_a != negation_b:
                signal = "opposite_polarity_overlap"
                explanation = (
                    "The claims share key terms but differ in explicit negation. "
                    "This is a potential contradiction signal, not a verified finding."
                )
            elif len(shared_terms) >= 2 and numbers_a and numbers_b and numbers_a != numbers_b:
                signal = "numeric_disagreement"
                explanation = (
                    "The claims share key terms but contain different numeric values. "
                    "Check units, dates, populations, and context before drawing a conclusion."
                )
            elif len(shared_terms) >= 2:
                signal = "shared_topic_needs_semantic_review"
                explanation = (
                    "The claims share topical terms. Their logical relationship cannot be "
                    "established by lexical overlap alone."
                )
            else:
                signal = "insufficient_lexical_overlap"
                explanation = (
                    "The claims have limited shared terminology. Compare their sources and "
                    "definitions before deciding whether they conflict."
                )

        return {
            "agent": self.name,
            "status": "completed",
            "claim_a": claim_a,
            "claim_b": claim_b,
            "comparison": comparison,
            "potential_signal": signal,
            "shared_terms": shared_terms,
            "analysis_method": "deterministic_lexical_screen",
            "explanation": explanation,
            "verified_contradiction": False,
            "limitations": [
                "This is a lexical screening aid, not a semantic entailment model.",
                "Different wording, scope, dates, units, or populations can change the meaning.",
                "A human must review the original sources before treating claims as contradictory.",
            ],
        }


contradiction_agent = ContradictionAgent()
