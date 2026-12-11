# TAS Architecture

## Layers

1. **AI Intelligence Engine** — multi-agent orchestrator (Scout, Extractor, Skeptic, Contradiction, Reliability, Assessment, Auditor)
2. **Contradiction Intelligence** — claim/evidence graph, typed conflicts, explainable scores
3. **Cryptographic Evidence Vault** — SHA-256 content + metadata fingerprints, offline bundle verification
4. **Gno.land Realm** — investigation, evidence, claim, contradiction, assessment, verification, dispute, reputation
5. **Public Intelligence Explorer** — React dashboard distinguishing AI-generated vs verified vs disputed

## Data flow

```
User submits investigation + sources
        ↓
Scout normalizes evidence → SHA-256 fingerprints
        ↓
Extractor produces claims with support links
        ↓
Skeptic searches for counter-evidence links
        ↓
Contradiction engine emits typed conflicts (never force-resolves)
        ↓
Reliability assigns heuristic indicators (not truth scores)
        ↓
Assessment produces summary + assessment hash
        ↓
Auditor re-verifies hashes
        ↓
Optional: wallet registers hashes on Gno.land
        ↓
Independent reviewers verify / dispute
```

## Trust boundary

On-chain data = provenance of submissions.  
Off-chain AI = assistive analysis.  
Independent humans = verification layer.
