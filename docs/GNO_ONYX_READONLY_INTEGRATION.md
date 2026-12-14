# TAS Onyx read-only Gno registry integration

This feature branch adds read-only FastAPI endpoints that invoke the local `gnokey query vm/qeval` command against the configured Gno RPC. It does not sign transactions, write evidence, deploy realms, or access wallet secrets.

## Verified target

- Network: Onyx testnet
- Chain ID: `onyx-1`
- RPC: `https://rpc.onyx.testnets.gno.land:443`
- Realm: `gno.land/r/g13qnpystxks5h9tgr9807l5wjrfy2zsgkjgkn03/evidence`

The owner/path and a first test record were verified by the project operator using gnokey on 2026-12-14. The application must still query the configured endpoint successfully before presenting live chain state.

## Configuration

Set these in the local, untracked `.env` file:

```dotenv
GNO_ENABLED=false
GNO_RPC=https://rpc.onyx.testnets.gno.land:443
GNO_CHAIN_ID=onyx-1
GNO_PACKAGE_PATH=gno.land/r/g13qnpystxks5h9tgr9807l5wjrfy2zsgkjgkn03/evidence
GNO_BINARY=gnokey
GNO_TIMEOUT_SECONDS=45
```

`GNO_ENABLED=false` intentionally remains false. It is a write/signer safety switch; read-only queries do not require it. Install `gnokey` and ensure it is on the backend process PATH. The adapter passes each argument separately to a subprocess and only permits fixed read functions.

## Endpoints

- `GET /api/chain/registry/count` — returns the on-chain record count.
- `GET /api/chain/registry/evidence/{evidence_id}` — checks `Exists(evidence_id)`.
- `POST /api/chain/registry/verify` — body: `{"evidence_id":"…","fingerprint":"64 hex chars"}`; checks `VerifyFingerprint`.

The adapter constructs Gno expressions using JSON-escaped string literals, applies input bounds, uses a subprocess timeout, and never exposes a signing or write operation.

## Limitations

- These endpoints require `gnokey` installed where the backend runs. They are not browser-wallet calls.
- A reachable RPC or a successful query does not prove mainnet deployment.
- Onyx is a testnet. The hackathon mainnet requirement remains separate.
- Do not set the application status to on-chain verified unless the count/Exists/fingerprint queries return the expected values from the configured network.
- No private key, mnemonic, wallet password, or seed phrase belongs in environment variables or Git.
