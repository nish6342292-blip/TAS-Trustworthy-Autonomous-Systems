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
| POST | `/api/research` | Search for sources and retrieve readable source content |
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

Before enabling blockchain submission:

1. Confirm the target network and chain ID in the wallet.
2. Confirm that the configured realm path belongs to the submitting address.
3. Validate the Gno package with the current Gno toolchain.
4. Review the transaction's storage deposit and network fee in Adena.
5. Submit only after explicit wallet approval.
6. Verify the transaction hash/height and query the package on the same network.

The current backend defaults to `GNO_ENABLED=false`. The package path in `backend/config.py` must be reconciled with the actual deployment wallet before enabling it. Never treat a local database record or a frontend “READY” label as proof of an on-chain record.

## Security notes

- Never commit wallet seed phrases, private keys, or real API secrets.
- Keep local credentials in an untracked `.env` file.
- Treat search results and retrieved webpages as untrusted input.
- Do not describe a research finding as verified truth solely because an agent returned it.


## Quality gates

The repository includes a GitHub Actions workflow that runs the Python test suite and the frontend production build for feature-branch pushes and pull requests. Run the same checks locally:

```powershell
& ".\\.venv\\Scripts\\python.exe" -m pytest -q
cd frontend
npm ci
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
