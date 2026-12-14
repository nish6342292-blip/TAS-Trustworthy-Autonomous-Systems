# TAS Intelligence Network — 60-second demo

## Before recording
1. Start the FastAPI backend from the repository root: `python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`.
2. Start the frontend from `frontend`: `npm run dev`.
3. Confirm `/health`, `/api/agents/status`, `/api/investigations`, and `/api/chain/status` respond.
4. Use existing non-sensitive sample evidence. Do not display API keys, private keys, wallet recovery phrases, or personal data.

## 0–10 seconds — Boot and live status
Show the Intelligence Core, FastAPI status pill, investigation/evidence counts, and the five-stage workflow. Explain that metrics are read from the local FastAPI API and refresh every 10 seconds.

## 10–22 seconds — Research and agent telemetry
Enter a specific research question in Research Console and run it. Show the request result and operations feed. Explain that this branch polls the existing REST API; it does not claim a WebSocket/SSE stream.

## 22–36 seconds — Evidence registry
Select an existing evidence record. Show its stored SHA-256 fingerprint and the local agent status. Explain that the fingerprint detects content changes but does not prove a claim is true.

## 36–49 seconds — Tamper demonstration
In Tamper & Merkle Lab, edit one character and select “Mutate one byte & re-hash”. Show the original and mutated SHA-256 values diverge. This is a browser-local demonstration and does not modify a stored evidence record.

## 49–60 seconds — Merkle and chain boundary
Show the locally recomputed SHA-256 Merkle root/proof for the evidence fingerprints returned by the API. Finish on Gno Network Status. State the actual RPC/write status displayed. Do not claim mainnet deployment or on-chain evidence registration unless independently confirmed on the target network.

## Technical honesty
- The 3D view is a schematic React Three Fiber visualization, not a geographic tracker or a 200k-particle GPGPU simulation.
- The integrity demo uses Web Crypto SHA-256 in a Web Worker.
- The Merkle view is computed locally from API-returned fingerprints; it is not a published on-chain root.
- The event feed reflects polling snapshots; a backend SSE/WebSocket endpoint is not part of this branch.
- Chain write operations remain governed by the backend's configured disabled/unverified state.
