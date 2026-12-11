"""Unit tests for Contradiction Intelligence engine."""
from backend.services.contradiction import detect_contradictions, contradiction_graph_nodes_edges


def test_direct_contradiction_closed_open():
    claims = [
        {"id": "c1", "text": "The bridge is closed as of December 1.", "support_ids": ["e1"], "contradict_ids": []},
        {"id": "c2", "text": "The bridge reopened on December 5 after repairs.", "support_ids": ["e2"], "contradict_ids": []},
    ]
    results = detect_contradictions(claims)
    types = {r.contradiction_type for r in results}
    assert "direct" in types or "temporal" in types or "partial" in types
    assert any(r.claim_a_id == "c1" for r in results)


def test_duplicate_detection():
    claims = [
        {"id": "c1", "text": "The facility was shut down on Monday morning.", "support_ids": [], "contradict_ids": []},
        {"id": "c2", "text": "The facility was shut down on Monday morning.", "support_ids": [], "contradict_ids": []},
    ]
    results = detect_contradictions(claims)
    assert any(r.contradiction_type == "duplicate" for r in results)


def test_unsupported_claim():
    claims = [
        {"id": "c1", "text": "An unsupported assertion without any evidence link.", "support_ids": [], "contradict_ids": []},
    ]
    results = detect_contradictions(claims)
    assert any(r.contradiction_type == "unsupported" for r in results)


def test_temporal_dates():
    claims = [
        {"id": "c1", "text": "Event occurred on 2026-01-15 according to report A.", "support_ids": ["e1"], "contradict_ids": []},
        {"id": "c2", "text": "Event occurred on 2026-03-20 according to report B.", "support_ids": ["e2"], "contradict_ids": []},
    ]
    results = detect_contradictions(claims)
    assert len(results) >= 1


def test_graph_structure():
    claims = [{"id": "c1", "text": "Claim A", "support_ids": ["e1"], "contradict_ids": [], "confidence": 70}]
    evidence = [{"id": "e1", "source_ref": "https://example.com", "content_hash": "abc"}]
    contradictions = [{
        "id": "cx1", "claim_a_id": "c1", "claim_b_id": "c2",
        "contradiction_type": "direct", "explanation": "test", "confidence": 80,
    }]
    graph = contradiction_graph_nodes_edges(claims, evidence, contradictions)
    assert "nodes" in graph and "edges" in graph
    assert any(n["id"] == "c1" for n in graph["nodes"])
    assert any(n["id"] == "e1" for n in graph["nodes"])
