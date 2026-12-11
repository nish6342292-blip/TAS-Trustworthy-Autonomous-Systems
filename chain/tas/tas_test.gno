package tas

import (
	"testing"
)

func TestRegisterInvestigation(cur realm, t *testing.T) {
	id := RegisterInvestigation(cross(cur), "Bridge Closure Dispute", "Conflicting reports on bridge status", "infrastructure")
	if id == "" {
		t.Fatal("expected non-empty investigation ID")
	}
	inv := GetInvestigation(id)
	if inv.Title != "Bridge Closure Dispute" {
		t.Fatalf("title mismatch: got %q", inv.Title)
	}
	if inv.Status != StatusOpen {
		t.Fatalf("expected status open, got %s", inv.Status)
	}
	if CountInvestigations() < 1 {
		t.Fatalf("expected at least 1 investigation, got %d", CountInvestigations())
	}
}

func TestRegisterEvidence(cur realm, t *testing.T) {
	id := RegisterInvestigation(cross(cur), "Hash Test", "desc", "test")
	hash := "a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456"
	eid := RegisterEvidence(cross(cur), id, "https://example.com/report", hash, "news")
	if eid == "" {
		t.Fatal("expected evidence ID")
	}
	ev := GetEvidence(eid)
	if ev.ContentHash != hash {
		t.Fatalf("hash mismatch")
	}
	if CountEvidence() < 1 {
		t.Fatal("expected evidence count >= 1")
	}
}

func TestFullLifecycle(cur realm, t *testing.T) {
	invID := RegisterInvestigation(cross(cur), "Temporal Conflict Case", "Source A says closed, Source B says open", "infra")
	hashA := "1111111111111111111111111111111111111111111111111111111111111111"
	hashB := "2222222222222222222222222222222222222222222222222222222222222222"
	evA := RegisterEvidence(cross(cur), invID, "https://news.a/closure", hashA, "news")
	evB := RegisterEvidence(cross(cur), invID, "https://news.b/reopen", hashB, "news")
	clA := RegisterClaim(cross(cur), invID, "Bridge is closed as of 2026-12-01", "https://news.a", 85, evA, "")
	clB := RegisterClaim(cross(cur), invID, "Bridge reopened on 2026-12-05", "https://news.b", 80, evB, "")
	cxID := RegisterContradiction(cross(cur), invID, clA, clB, evA+","+evB, RelTemporal,
		"Temporal inconsistency: closure reported after reopen date in opposing source", 90)
	if cxID == "" {
		t.Fatal("expected contradiction ID")
	}
	reportHash := "3333333333333333333333333333333333333333333333333333333333333333"
	asID := SubmitAssessment(cross(cur), invID, reportHash, "Unresolved temporal conflict between sources", 70)
	if asID == "" {
		t.Fatal("expected assessment ID")
	}
	inv := GetInvestigation(invID)
	if inv.Status != StatusAssessed {
		t.Fatalf("expected assessed, got %s", inv.Status)
	}
	if inv.AssessmentHash != reportHash {
		t.Fatal("assessment hash not stored")
	}
	if len(inv.EvidenceIDs) != 2 {
		t.Fatalf("expected 2 evidence, got %d", len(inv.EvidenceIDs))
	}
	if len(inv.ClaimIDs) != 2 {
		t.Fatalf("expected 2 claims, got %d", len(inv.ClaimIDs))
	}
	if len(inv.ContradictIDs) != 1 {
		t.Fatalf("expected 1 contradiction, got %d", len(inv.ContradictIDs))
	}
	if CountContradictions() < 1 {
		t.Fatal("expected contradiction count >= 1")
	}
}

func TestRender(cur realm, t *testing.T) {
	RegisterInvestigation(cross(cur), "Render Test Inv", "A test investigation for Render", "demo")
	out := Render("")
	if out == "" {
		t.Fatal("Render returned empty")
	}
	if !contains(out, "TAS") {
		t.Fatal("Render missing title")
	}
	if !contains(out, "Render Test Inv") {
		t.Fatal("Render missing investigation title")
	}
}

func contains(s, substr string) bool {
	for i := 0; i+len(substr) <= len(s); i++ {
		if s[i:i+len(substr)] == substr {
			return true
		}
	}
	return false
}
