# TAS — Autonomous AI Intelligence & On-chain Verification Network

**Investigate. Corroborate. Challenge. Verify. Preserve.**

Decentralized AI investigation protocol for the [Gnome Tavern Hackathon 2026](https://dorahacks.io/hackathon/gnome-tavern) on **Gno.land**.

TAS is not another AI summarizer with blockchain decoration. It is a verification protocol:

1. Multi-agent swarm investigates a question or incident  
2. Contradiction Intelligence finds and **preserves** disagreement  
3. Evidence is fingerprinted (SHA-256) and registered on Gno.land  
4. Independent reviewers verify or dispute — no self-verification  
5. Public explorer shows AI vs independently verified vs disputed state  

---

## Architecture

| Layer | Stack |
|-------|--------|
| Smart contract | Gno realm `gno.land/r/demo/tas` |
| Backend | Python 3.12 · FastAPI · SQLAlchemy · SQLite |
| AI agents | Scout · Extractor · Skeptic · Contradiction · Reliability · Assessment · Auditor |
| Frontend | React · TypeScript · Vite · Tailwind · React Flow |
| Chain | Gno.land testnet / mainnet · Adena wallet |

### Signature feature: Contradiction Intelligence

Claims and evidence form a graph. The engine detects:

- Direct polarity conflicts  
- Temporal inconsistencies  
- Partial / numeric conflicts  
- Unsupported assertions  
- Near-duplicate claims  

Unresolved contradictions are **kept open** for human review — never force-resolved into a false consensus.

---

## Quick start

### Prerequisites

- Python 3.12+  
- Node 18+  
- Gno toolchain v1.8+ (`curl -fsSL https://raw.githubusercontent.com/gnolang/gno/master/misc/install.sh | sh`)  
- On Windows: use PowerShell for app commands; use **WSL Ubuntu** for Gno tooling  

### Backend

```powershell
cd TAS-Trustworthy-Autonomous-Systems
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn backend.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs  

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173  

### Gno realm (tests)

```bash
export PATH="$HOME/.gno/bin:$PATH"
cd chain/tas
gno test .
```

### Run tests

```powershell
pytest tests/ -v
```

---

## Demo flow (90 seconds)

1. **New Investigation** — paste two conflicting public sources (e.g. “bridge closed” vs “bridge reopened”)  
2. Watch **agent timeline**: Scout → Extractor → Skeptic → Contradiction → Assessment → Auditor  
3. Open **Contradiction Graph** — interactive claim/evidence nodes  
4. Open **Evidence Vault** — SHA-256 fingerprints, integrity status  
5. **Verification Center** — independent reviewer submits agree/disagree  
6. **On-chain Explorer** — realm path, chain ID, registration payloads for Adena/gnokey  

---

## Gno deployment

### Testnet (onyx)

```bash
gnokey add tas-deployer
# Fund via https://faucet.gno.land

gnokey maketx addpkg \
  -pkgpath "gno.land/r/<YOUR_G1_ADDR>/tas" \
  -pkgdir ./chain/tas \
  -gas-fee 5000ugnot -gas-wanted 8000000 \
  -chainid onyx-1 \
  -remote https://rpc.onyx.testnets.gno.land:443 \
  tas-deployer
```

### Mainnet (required for Gnome Tavern eligibility)

```bash
# RPC: https://rpc.gno.land/  ·  Chain ID: gnoland-1
gnokey maketx addpkg \
  -pkgpath "gno.land/r/<YOUR_G1_ADDR>/tas" \
  -pkgdir ./chain/tas \
  -gas-fee 5000ugnot -gas-wanted 8000000 \
  -chainid gnoland-1 \
  -remote https://rpc.gno.land:443 \
  tas-deployer
```

Update `GNO_REALM_PATH` in `.env` after deploy.  
**Never publish private keys.** Confirm deployment on gnoweb before claiming success.

---

## Security & trust model

- No private keys in code or logs  
- Evidence **content** stays off-chain; only hashes go on-chain  
- AI confidence ≠ verified truth — UI and API always label this  
- Self-verification of assessments is blocked  
- Duplicate evidence hashes rejected  
- On-chain records prove *who submitted what when*, not that the content is true  

---

## Project layout

```
TAS-Trustworthy-Autonomous-Systems/
├── chain/tas/          # Gno realm + tests
├── backend/            # FastAPI, agents, services
├── frontend/           # React command center
├── tests/              # pytest
├── docs/               # Architecture, API, security, deployment
├── scripts/            # Setup / run helpers
├── requirements.txt
├── .env.example
└── README.md
```

---

## Hackathon notes

- **Deadline:** 18 Dec 2026 01:00 UTC  
- **Mainnet deployment is mandatory** for judging eligibility  
- Judging: Technical 40% · User appeal 20% · Creativity 20% · Docs/demo 20%  

### What is implemented and verified

| Component | Status |
|-----------|--------|
| Gno realm compile + unit tests | ✅ Pass |
| Multi-agent pipeline (deterministic) | ✅ |
| Contradiction engine + graph API | ✅ |
| SHA-256 evidence fingerprints + tamper detect | ✅ |
| FastAPI + SQLite persistence | ✅ |
| Verification & dispute flows | ✅ |
| React command center + graph UI | ✅ |
| Blockchain status + tx payload builders | ✅ |
| Pytest suite | ✅ |
| Testnet / mainnet deploy scripts | 📄 Documented (requires funded key) |

Optional LLM (OpenAI-compatible) is supported via env vars; agents fall back to deterministic logic without a key.

---

## License

MIT — built for Gnome Tavern 2026 / Gno.land.
