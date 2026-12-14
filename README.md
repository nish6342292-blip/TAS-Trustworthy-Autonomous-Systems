# TAS — Trustworthy Autonomous Systems

TAS is an autonomous research and evidence-integrity platform. It combines a FastAPI backend, a React/TypeScript dashboard, agent modules for research/evidence/contradiction analysis, a SQLite evidence store, and SHA-256 fingerprinting.

> **Development status:** The local dashboard and FastAPI service have been exercised successfully. Research retrieval returned three readable source pages in a sample run. Local investigations and fingerprints are not proof of on-chain deployment. Gno.land submission is not yet verified.

## Architecture

- **Frontend:** React, TypeScript, Vite, Three.js / React Three Fiber.
- **Backend:** FastAPI with Pydantic models.
- **Persistence:** SQLite via SQLAlchemy.
- **Agents:** research, evidence, contradiction, and verification.
- **Integrity:** canonical JSON serialization followed by SHA-256 fingerprinting.
- **Blockchain:** Gno.land realm integration is a planned/disabled integration until a successful transaction and on-chain query are verified.

## Local development

Run the backend from the repository root:

```powershell
..venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

If the virtual environment does not exist, create it with `python -m venv .venv` and install dependencies with `& ".\\.venv\\Scripts\\python.exe" -m pip install -r requirements.txt`. This direct interpreter invocation also avoids PowerShell script-policy issues.

In a second PowerShell window, run the frontend:

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

Open the Vite URL shown in the terminal (normally http://localhost:5173).

Health check: http://127.0.0.1:8000/health  
API docs: http://127.0.0.1:8000/docs

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health and configured environment |
| GET | `/api/agents/status` | Agent readiness |
| POST | `/api/research` | Search, retrieve, deduplicate, and relevance-rank public sources |\n| POST | `/api/analysis` | Optional Featherless-compatible advisory analysis with source-ID validation |\n| GET | `/api/chain/status` | Read-only Gno RPC node status; not proof of realm deployment |\n| GET | `/api/chain/transactions/{hash}` | Read-only transaction inclusion inspection; not proof of TAS record storage |
| POST | `/api/investigations` | Create an investigation |
| GET | `/api/investigations` | List local investigations |
| GET | `/api/investigations/{id}` | Read one investigation |
| POST | `/api/evidence` | Validate and save evidence against an investigation |
| GET | `/api/investigations/{id}/evidence` | List evidence for an investigation |
| POST | `/api/contradictions` | Compare two claims |
| POST | `/api/verification` | Generate and store a SHA-256 fingerprint |
| POST | `/api/verification/compare` | Compare a submitted fingerprint with the stored fingerprint |

## Evidence integrity model

A SHA-256 fingerprint is a content-integrity check. It can show whether a later canonicalized record matches the fingerprint stored by TAS. It does **not**, by itself, prove that a claim is true, that a source is trustworthy, or that the record has been published on a blockchain.

Research results should retain source URLs, retrieval status, and the retrieved text so a reviewer can inspect the evidence. Reliability is currently initialized as `unassessed`; do not present it as an automated truth score.

## Gno.land deployment checklist

Read [the Gno mainnet deployment and verification runbook](docs/GNO_MAINNET_DEPLOYMENT.md) before configuring any mainnet transaction. A read-only mainnet RPC does not enable writes, and the package owner path must match the signing wallet.

Before enabling blockchain submission:

1. Confirm the target network and chain ID in the wallet.
2. Confirm that the configured realm path belongs to the submitting address.
3. Validate the Gno package with the current Gno toolchain.
4. Review the transaction's storage deposit and network fee in Adena.
5. Submit only after explicit wallet approval.
6. Verify the transaction hash/height and query the package on the same network.

Copy `.env.example` to `.env` for the documented mainnet read-only settings; keep `GNO_ENABLED=false` until the realm owner, package path, wallet, and transaction path have been validated. The current backend defaults to `GNO_ENABLED=false`. The package path in `backend/config.py` must be reconciled with the actual deployment wallet before enabling it. Never treat a local database record or a frontend “READY” label as proof of an on-chain record.

## Security notes

- Never commit wallet seed phrases, private keys, or real API secrets.
- Keep local credentials in an untracked `.env` file.
- Treat search results and retrieved webpages as untrusted input.
- Do not describe a research finding as verified truth solely because an agent returned it.


## Quality gates

The repository uses one canonical GitHub Actions workflow for feature-branch pushes and pull requests into `main`. It runs the Python test suite, frontend ESLint, and a production build (which also performs the TypeScript project build). Superseded duplicate workflows have been removed. Run the same checks locally:

```powershell
& ".\\.venv\\Scripts\\python.exe" -m pytest -q
cd frontend
npm ci
npm run lint
npm run build
```

## Hackathon verification checklist

- [ ] Research results retain source URLs, retrieval status, and readable content.
- [ ] Evidence is saved with a canonical SHA-256 fingerprint.
- [ ] Verification recomputes the digest from the currently stored evidence, so database edits are detected.
- [ ] Chain status remains unverified until a real transaction and independent Gno.land query are recorded.
- [ ] Confirm the target network, account, package path, package source, gas and storage deposit before wallet approval.
- [ ] Publish a demo video and a reproducible deployment/verification walkthrough.

**Deployment caution:** The checked-in realm manifest currently contains a different package owner path from the wallet address used in the Onyx deployment work. Reconcile the manifest and target network before submitting any package. Do not enable blockchain writes merely because the local API is healthy.


## Integration implementation branch

The branch `feat/tas-hackathon-full-integrations` adds:
- Query-aware source relevance scoring, canonical URL deduplication, source-type hints, retrieval timestamps, content SHA-256 metadata, and explicit low-relevance filtering.
- SSRF guardrails for non-HTTP URLs, localhost/private/reserved IP destinations, redirect re-validation, response-size limits, bounded redirects, and request timeouts.
- An optional Featherless-compatible analysis endpoint (`POST /api/analysis`). Model output is schema-validated and may reference only source IDs supplied in the request. If no key is configured, the endpoint returns a clearly labelled deterministic fallback.
- A read-only Adena inspection adapter in the frontend. It reads account/network status only; it does not sign or submit transactions.
- Read-only Gno RPC node and transaction inspection endpoints. A successful transaction query is not treated as proof that the TAS realm contains the expected evidence fingerprint.

### Optional Featherless configuration

Add these values to your local, untracked `.env` only when you have a valid provider key:

```dotenv
AI_PROVIDER=featherless
FEATHERLESS_BASE_URL=https://api.featherless.ai/v1
FEATHERLESS_API_KEY=
FEATHERLESS_MODEL=
AI_TIMEOUT_SECONDS=35
```

Without a key, keep `AI_PROVIDER=none`. Never commit credentials.

### New integration endpoints

- `POST /api/analysis` with `{ "question": "...", "sources": [...] }`
- `GET /api/chain/status`
- `GET /api/chain/transactions/{64-character-hex-hash}`

### Important blockchain boundary

The Adena adapter currently performs read-only inspection. The Gno RPC adapter reads node status and transaction inclusion only. **Wallet transaction construction, realm deployment, and independent realm-record verification are not enabled by this code.** The exact package owner path, deployed realm API, target chain ID, and official hackathon network must be confirmed before adding a write path. Do not set `GNO_ENABLED=true` based on an RPC response alone.


## Antigravity 3D command-centre interface

The branch `feat/tas-antigravity-3d-command-centre` adds a responsive spatial intelligence dashboard:
- An animated Three.js / React Three Fiber signal-topology field with floating agent nodes and connection paths.
- A workflow tracker that reads the existing agent-status and Gno-chain-status APIs.
- A technology-stack panel that distinguishes active runtime technologies from optional native adapters.
- Responsive layouts, reduced-motion support, and a graceful 3D loading/error fallback.

**Map semantics:** the 3D network is a schematic of TAS processing stages, not a geographic map or real-world location tracker. The workflow panel displays API-reported service states; it does not claim blockchain writes or realm verification. Go, C, and C++ are shown as optional future native-adapter technologies, not as existing production modules.
