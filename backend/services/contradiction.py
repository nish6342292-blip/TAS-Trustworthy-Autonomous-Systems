"""Deterministic, explainable contradiction analysis for extracted claims.

This module intentionally favors transparent heuristics over pretending that
lexical similarity is proof. Ambiguous pairs are retained as review candidates.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from itertools import combinations
import re
from typing import Any


@dataclass
class ContradictionResult:
    claim_a_id: str
    claim_b_id: str
    contradiction_type: str
    explanation: str
    confidence: int
    evidence_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_NEGATION = re.compile(r"\b(not|no|never|closed|reopened|open|false|true|denied|approved|rejected|failed|succeeded)\b", re.I)
_DATE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")


def _normal(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()


def _tokens(text: str) -> set[str]:
    return {t for t in _normal(text).split() if len(t) > 2}


def detect_contradictions(claims: list[dict[str, Any]]) -> list[ContradictionResult]:
    results: list[ContradictionResult] = []
    for claim in claims:
        if not claim.get("support_ids"):
            results.append(ContradictionResult(
                claim_a_id=str(claim.get("id", "")), claim_b_id="",
                contradiction_type="unsupported",
                explanation="This claim has no linked supporting evidence; treat it as unsubstantiated.",
                confidence=100, evidence_ids=[],
            ))
    for a, b in combinations(claims, 2):
        aid, bid = str(a.get("id", "")), str(b.get("id", ""))
        ta, tb = _normal(str(a.get("text", ""))), _normal(str(b.get("text", "")))
        if not ta or not tb:
            continue
        shared = _tokens(ta) & _tokens(tb)
        overlap = len(shared) / max(1, min(len(_tokens(ta)), len(_tokens(tb))))
        evidence = list(dict.fromkeys((a.get("support_ids") or []) + (b.get("support_ids") or [])))
        if ta == tb:
            results.append(ContradictionResult(aid, bid, "duplicate",
                "The claims have identical normalized wording; deduplicate or treat as corroboration.",
                100, evidence))
            continue
        da, db = _DATE.findall(str(a.get("text", ""))), _DATE.findall(str(b.get("text", "")))
        state_a = set(re.findall(r"\b(closed|open|reopened|operational|failed|succeeded|approved|rejected)\b", ta))
        state_b = set(re.findall(r"\\b(closed|open|reopened|operational|failed|succeeded|approved|rejected)\\b", tb))
        opposing = bool(state_a and state_b and state_a != state_b)
        if shared and da and db and da[0] != db[0]:
            results.append(ContradictionResult(aid, bid, "temporal",
                f"The claims share subject wording but cite different dates ({da[0]} vs {db[0]}). Verify whether this is a timeline change or a factual conflict.",
                75, evidence))
            continue
        na, nb = bool(_NEGATION.search(ta)), bool(_NEGATION.search(tb))
        if shared and opposing and (overlap >= 0.20 or len(shared) >= 1):
            results.append(ContradictionResult(aid, bid, "direct",
                "The claims refer to overlapping subject matter but report different operational states. Preserve both sources and request contextual review.",
                min(90, 60 + int(overlap * 30)), evidence))
        elif overlap >= 0.35 and na != nb:
            results.append(ContradictionResult(aid, bid, "direct",
                "The claims share substantial wording but differ in polarity or state terms. Human review is required before treating either as correct.",
                min(90, 55 + int(overlap * 35)), evidence))
        elif overlap >= 0.55:
            results.append(ContradictionResult(aid, bid, "partial",
                "The claims are strongly related but not semantically identical; compare scope, time, and source context.",
                55, evidence))
    return results


def contradiction_graph_nodes_edges(
    claims: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for c in claims:
        cid = str(c.get("id", ""))
        nodes.append({"id": cid, "type": "claim", "label": str(c.get("text", ""))[:120],
                      "confidence": c.get("confidence", 0)})
        for eid in c.get("support_ids") or []:
            edges.append({"id": f"{eid}-{cid}", "source": str(eid), "target": cid, "type": "supports"})
    for e in evidence:
        eid = str(e.get("id", ""))
        nodes.append({"id": eid, "type": "evidence", "label": str(e.get("source_ref") or eid),
                      "content_hash": e.get("content_hash")})
    for cx in contradictions:
        a, b = str(cx.get("claim_a_id", "")), str(cx.get("claim_b_id", ""))
        if a and b:
            edges.append({"id": str(cx.get("id", f"{a}-{b}")), "source": a, "target": b,
                          "type": "contradicts", "label": str(cx.get("contradiction_type", "possible"))})
    return {"nodes": nodes, "edges": edges}
