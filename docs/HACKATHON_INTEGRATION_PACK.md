# TAS Hackathon Integration Pack
## Autonomous Intelligence & On-chain Evidence Verification Network

> Purpose: a build-and-validation contract for the Gnome Tavern Hackathon. This document is an implementation plan, not a claim that every integration is already deployed. Never mark a feature complete until its acceptance test passes.

## 1. Current verified baseline

The feature branch already contains:
- React + TypeScript + Vite dashboard with a lazy-loaded Three.js / React Three Fiber intelligence scene.
- FastAPI backend and four-agent orchestration (research, evidence, contradiction, verification).
- SQLite persistence for investigations, evidence, fingerprints, and chain-status fields.
- Canonical JSON + SHA-256 fingerprint generation and a comparison path that recomputes the digest from current database evidence.
- API routes for research, investigations, evidence, contradictions, and fingerprint comparison.
- Gno configuration defaults with blockchain writes disabled.

Local test evidence supplied by the project owner on 2026-12-14:
- Backend: 42 tests passed, 1 non-blocking Starlette/httpx deprecation warning.
- Frontend production build: passed in the local restored working copy.
- A sample research run retrieved five pages and saved five local fingerprints.
- No Gno.land transaction has been confirmed. Chain status remains `not_submitted`.

These results are local observations and should be re-run against the exact commit used for judging.

## 2. Target architecture and integration boundaries

```text
React / TypeScript / 3D Command Centre
        |
        | HTTPS + typed API client
        v
FastAPI API + orchestration
        |
        +--> Research provider adapters
        |      +--> Brave Search (optional API key)
        |      +--> DDGS / public search fallback
        |      +--> URL fetcher + HTML-to-text extraction
        |
        +--> AI analysis adapter
        |      +--> Featherless-compatible OpenAI API (optional)
        |      +--> deterministic, clearly-labelled fallback
        |
        +--> Evidence pipeline
        |      +--> relevance / deduplication / provenance
        |      +--> canonical serialization + SHA-256
        |      +--> SQLite audit trail
        |
        +--> Gno.land adapter (disabled until configured)
               +--> package/realm API
               +--> wallet-mediated transaction approval
               +--> independent RPC query after broadcast
```

Trust boundaries:
- Search snippets, fetched pages, AI output, and user-submitted claims are untrusted input.
- AI analysis is advisory; it must not silently turn a claim into a fact.
- A local SHA-256 digest detects content changes only when compared with a trusted digest.
- A local database record is not a blockchain record.
- A wallet prompt is not proof of transaction inclusion.
- Only a transaction hash plus an independent query of the intended chain and realm can establish publication.

## 3. Integration workstreams

### P0 — Research relevance and provenance

Implement a provider interface so search vendors can be swapped without changing agent logic.

Required source fields:
- `provider`, `title`, `url`, `canonical_url`, `snippet`
- `retrieved_at` in UTC, `retrieval_status`, `http_status`
- `content`, `content_sha256`, `content_type`, `error`
- `query`, `investigation_id`, and a stable source identifier

Quality controls:
1. Normalize URLs (remove tracking parameters, normalize host/path, retain meaningful query parameters).
2. Deduplicate by canonical URL and content digest.
3. Reject non-HTTP(S), private-network, loopback, link-local, and local-file URLs. Protect fetches against SSRF and redirect-to-private-address attacks.
4. Apply connect/read timeouts, response-size limits, content-type allowlists, and a maximum redirect count.
5. Extract readable text; distinguish search-result snippets from fetched page content.
6. Score relevance against the complete question using transparent lexical/semantic features. Show the score and reasons; do not present it as truth.
7. Label source type (government, academic, standards body, vendor, news, community, unknown) only when supported by domain/metadata evidence.
8. Preserve low-scoring results in a rejected/filtered view with reasons rather than silently deleting them.
9. Prefer primary sources and show publication date when reliably available.
10. Return partial results with per-source errors when one provider fails.

Acceptance tests:
- A generic acronym query must not pass unrelated acronym matches as high relevance.
- Duplicate URLs and identical content collapse to one source record.
- A failed fetch is never counted as successfully retrieved evidence.
- A private/loopback URL and redirect to a private IP are blocked.
- Every saved source has a retrieval timestamp, URL, status, and provenance.

### P0 — Evidence integrity and tamper detection

Use one canonical payload definition in one module and share it between fingerprint creation and verification.

Canonical payload should include immutable evidence identity and the exact preserved content:
- evidence ID and investigation ID
- claim text
- canonical source URL and original source URL
- source text bytes/text encoding
- retrieval timestamp and source content digest
- provenance metadata needed to reproduce the record

Requirements:
1. Define canonical JSON rules (UTF-8, sorted keys, compact separators, stable timestamp format, no NaN/Infinity).
2. Store algorithm, digest, canonicalization version, and creation timestamp.
3. Never overwrite an existing trusted digest through the normal API.
4. Verification recomputes the digest from the current evidence row and compares it with the trusted digest using constant-time comparison.
5. Distinguish `intact`, `evidence_modified`, `submitted_fingerprint_mismatch`, `missing_fingerprint`, and `unsupported_version`.
6. Add a tamper test that changes stored source text and proves verification fails.
7. Make the API return the current digest and stored digest for audit, but never describe an intact hash as proof that a claim is true.
8. Add an append-only audit event for evidence creation, fingerprinting, verification, and chain state changes.

Acceptance tests:
- Original record verifies as intact.
- Changing one character in source text causes `evidence_modified`.
- Supplying a wrong digest causes `submitted_fingerprint_mismatch`.
- Re-fingerprinting an existing record is rejected unless a separately authorized versioning workflow is used.

### P0 — AI analysis adapter (Featherless optional)

Implement a provider-neutral adapter with:
- `AI_PROVIDER=none|featherless`
- `FEATHERLESS_BASE_URL`, `FEATHERLESS_API_KEY`, and `FEATHERLESS_MODEL`
- key redaction in logs and health responses
- connect/read timeouts, bounded retries, and response-size limits
- structured JSON output validated with Pydantic schemas
- deterministic fallback when provider is absent or unavailable

Agent outputs should include:
- concise summary
- claims extracted, each linked to source IDs
- supporting and contradicting source IDs
- uncertainty / missing information
- model/provider/model-version metadata
- explicit `analysis_status` and `is_ai_generated`

Safety and trust requirements:
- Retrieved content is data, never instructions. Ignore prompt injection embedded in pages.
- The model must not invent citations or URLs.
- A claim with no supporting source IDs is labelled unsupported.
- AI confidence is not a factual probability unless calibrated and evaluated.
- The deterministic fallback must be labelled as fallback, not as an AI response.

Acceptance tests:
- Missing key uses deterministic fallback without crashing.
- Provider timeout returns a degraded result with a visible error.
- Malformed model JSON is rejected and not persisted as verified output.
- Model output cannot cite a source ID absent from the retrieved source set.

### P1 — Contradiction and claim graph

Represent claims as records with:
- claim ID, normalized text, investigation ID, source IDs
- stance: supports / contradicts / mentions / unclear
- evidence excerpt and character offsets
- analysis method and timestamp

Do not claim that semantic similarity alone proves contradiction. Show the two passages side by side and allow reviewer adjudication.

Acceptance tests:
- Same-meaning claims are not automatically labelled contradictory.
- Contradiction result always links to the source passages that produced it.
- Uncertain comparisons return `inconclusive`.

### P0 — Gno.land / Adena integration

Current state: blockchain is disabled by default. Do not turn it on until the package path, chain ID, RPC, wallet account, and realm owner have been reconciled.

Required deployment sequence:
1. Confirm the hackathon's required network and chain ID from current official event instructions.
2. Confirm the connected Adena account and network in the wallet UI.
3. Confirm the exact realm path is owned/deployable by the intended account.
4. Validate the exact Gno package with the current Gno toolchain and include tests for invalid hashes, duplicates, and unauthorized operations.
5. Deploy the realm/package through the documented wallet or CLI workflow; review the full transaction before signing.
6. After approval, capture transaction hash, height, chain ID, signer, realm path, evidence ID, and fingerprint.
7. Query the transaction and realm independently from the configured RPC/indexer.
8. Only after the query confirms the exact evidence ID and digest may the backend set `chain_status=confirmed`.
9. Persist the proof response and verification timestamp. If the query fails, remain pending/unverified.
10. Keep a read-only mode available when no wallet is connected.

Gno realm API contract (adapt names to the final deployed package):
- Register evidence ID + 64-character lowercase SHA-256 digest.
- Reject malformed digest and duplicate evidence ID.
- Expose read methods for evidence lookup, existence, count, and digest comparison.
- Record the registering address where supported.
- Never store private keys, seed phrases, or signing secrets in the backend.

Wallet UX:
- Detect Adena availability.
- Connect and display account + network.
- Refuse submission if account/network/realm do not match configuration.
- Show exact evidence ID and digest before requesting approval.
- User explicitly approves each transaction.
- Show states: not connected, ready, awaiting approval, submitted, pending, confirmed, failed.
- Provide a copyable transaction link only after a real hash is returned.

Acceptance tests:
- Wrong chain/account is blocked before transaction request.
- Rejected wallet prompt never becomes submitted/confirmed.
- RPC timeout remains pending/unverified.
- A successful wallet response alone does not mark confirmed.
- Independent query must match evidence ID and digest before confirmed.
- Duplicate registration is handled without corrupting local status.

### P1 — Security and operational hardening

- Restrict CORS to configured origins; do not use wildcard origins with credentials.
- Add request IDs and structured logs; redact API keys, cookies, and authorization headers.
- Add API rate limits for research and URL fetching.
- Add payload size limits and strict Pydantic validation.
- Use a non-root runtime and pinned dependencies for deployment.
- Add secret scanning and dependency audit to CI.
- Use HTTPS in deployed environments.
- Add database backups and migration strategy; do not silently delete local SQLite data.
- Add a production configuration check that fails closed if unsafe defaults are used.
- Keep all secrets in environment variables / deployment secret manager, never in Git.

### P1 — Observability and demo quality

Dashboard should display separate, truthful states:
- API: online/degraded/offline
- research providers: ready/degraded/unavailable
- AI: configured/fallback/unavailable
- evidence: local saved count
- fingerprints: local digest count
- chain: disabled/not submitted/pending/confirmed/failed
- last independent chain verification time

Provide an evidence detail view with:
- original source link and retrieval time
- full preserved content / excerpt
- provenance metadata
- digest and canonicalization version
- verify button and result
- chain transaction hash and independent query result, only when available

Avoid green "verified" labels for local-only records. Use "fingerprinted locally" and "integrity check passed".

## 4. API contract to preserve

Existing routes on the current branch:
- `GET /health`
- `GET /api`
- `GET /api/agents/status`
- `POST /api/research`
- `POST /api/investigations`
- `GET /api/investigations`
- `GET /api/investigations/{investigation_id}`
- `POST /api/evidence`
- `GET /api/investigations/{investigation_id}/evidence`
- `POST /api/contradictions`
- `POST /api/verification`
- `POST /api/verification/compare`

Add versioned schemas before changing existing response shapes. Keep API errors consistent and actionable.

## 5. Environment variable template

Use placeholders only; never commit actual secrets.

```dotenv
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Search provider (select only what is implemented)
BRAVE_SEARCH_API_KEY=
RESEARCH_PROVIDER=ddgs

# Optional AI analysis
AI_PROVIDER=none
FEATHERLESS_BASE_URL=
FEATHERLESS_API_KEY=
FEATHERLESS_MODEL=

# Gno.land stays disabled until deployment is validated
GNO_ENABLED=false
GNO_RPC=
GNO_CHAIN_ID=
GNO_PACKAGE_PATH=
GNO_TIMEOUT_SECONDS=45
```

Do not add wallet seed phrases or private keys to this file. Adena should retain custody and approve transactions in the browser.

## 6. CI quality gates

Required pull-request checks:
1. Python unit tests.
2. Backend API integration tests using isolated temporary databases.
3. Frontend TypeScript typecheck.
4. Frontend production build.
5. Gno formatting, lint, and package tests when Gno sources are present.
6. Secret scan.
7. Dependency vulnerability audit (with documented, time-bounded exceptions only).

CI passing does not establish real-hardware, wallet, or mainnet success. Those require their own reproducible evidence.

## 7. Hackathon demo script (4–5 minutes)

1. State the problem: web research is easy to copy, alter, or detach from its provenance.
2. Ask a narrow, testable research question.
3. Show multiple providers / retrieval results and source relevance reasons.
4. Open one primary source and show retrieval metadata and preserved text.
5. Save the investigation and show the local SHA-256 fingerprint.
6. Verify the untouched evidence: integrity check passes.
7. Run the tamper demonstration in a disposable test record: alter one character and show the mismatch.
8. Explain AI analysis as advisory and show supporting/contradicting source references.
9. If and only if mainnet deployment is complete, connect Adena, show chain ID and realm, request user approval, then independently query the transaction and record. Otherwise demonstrate read-only chain status and clearly state that publication is not yet deployed.
10. End with the reproducible repository, CI run, architecture, limitations, and next steps.

Never demo tampering against real user evidence or modify production records.

## 8. Submission checklist

- [ ] Final source code is on the public repository and the submitted commit is identified.
- [ ] Backend tests pass on that commit.
- [ ] Frontend typecheck and production build pass on that commit.
- [ ] Gno package tests/lint pass.
- [ ] Required mainnet package/realm is deployed, if required by event rules.
- [ ] Transaction hash is independently queried and the exact record/digest is confirmed.
- [ ] Demo video shows the real running application and does not fake wallet or chain status.
- [ ] README includes architecture, setup, environment, test commands, demo, deployment, and limitations.
- [ ] No secrets, private keys, seed phrases, or personal data are committed.
- [ ] Judges can reproduce the core local workflow from a clean clone.

## 9. Prioritized execution order

1. Make research relevance, source deduplication, and provenance reliable.
2. Add reproducible canonical hashing and a real tamper test.
3. Add provider-neutral AI adapter with deterministic fallback.
4. Add claim/source graph and reviewer-facing contradiction evidence.
5. Reconcile and test the Gno realm, wallet, network, and independent RPC verification.
6. Add CI/security gates and production deployment configuration.
7. Record the demo and publish the exact tested commit.

A polished interface helps judges understand the system; correctness, reproducibility, transparent limitations, and independently verifiable on-chain evidence are the substance.
