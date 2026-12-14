# Gno.land mainnet deployment and verification

## Status in this repository

The Gno evidence realm source is checked in at `chain/gno.land/r/tas/evidence`. It exposes:

- `Register(cur realm, evidenceID, fingerprint)`
- `Exists(evidenceID)`
- `Get(evidenceID)`
- `VerifyFingerprint(evidenceID, fingerprint)`
- `Count()`, `List()`, and `ListPage(offset, limit)`

The realm validates a 64-character SHA-256 hexadecimal digest, blocks duplicate evidence IDs, and records the caller address.

**No mainnet deployment or successful TAS evidence-registration transaction is claimed by this repository.** The backend currently supports read-only node status and transaction-inclusion inspection. `POST /api/verification` fingerprints and stores records locally; it does not submit them to Gno.land. The `GNO_ENABLED` flag remains false by default.

## Mainnet network settings

Use the current official network settings:

| Setting | Mainnet |
| --- | --- |
| RPC | `https://rpc.gno.land:443` |
| Chain ID | `gnoland-1` |
| Realm browser | `https://gno.land` |

Onyx is the testnet (`onyx-1`) and is not mainnet. Mainnet has no faucet. A deployer needs spendable, unlocked mainnet GNOT before submitting a package. Do not treat testnet tokens or a reachable RPC as mainnet deployment readiness.

## 1. Confirm the realm owner before signing

The package manifest is:

```text
chain/gno.land/r/tas/evidence/gnomod.toml
```

Its `module` value is the package's canonical on-chain path. This repository uses an address-based namespace. Before deploying, confirm that:

1. The address embedded in `module` belongs to the wallet/key that will sign the deployment.
2. `GNO_PACKAGE_PATH` in your local `.env` exactly equals the `module` value.
3. The same wallet is the account that will register evidence records.
4. You are using mainnet, not Onyx.

The README records that the path used in the checked-in manifest may differ from the wallet used in earlier Onyx work. **Do not deploy until this ownership check is resolved.** Do not change the package owner path to a guessed address.

## 2. Safe local configuration

Copy `.env.example` to `.env` and keep `GNO_ENABLED=false`. Configure the mainnet RPC and chain ID for read-only status checks. Leave `GNO_PACKAGE_PATH` empty until the exact manifest path and signing-wallet ownership have been confirmed.

Never put a mnemonic, seed phrase, private key, wallet password, or raw key file in `.env`, Git, screenshots, or chat. Keep signing inside Adena or the local `gnokey` key store.

## 3. Inspect the public wallet address and mainnet balance

In Windows PowerShell (or a supported terminal with the Gno CLI installed), list the public key addresses in your local keybase:

```powershell
gnokey version
gnokey list
```

The output includes key names and public `g1…` addresses. Compare the address with the address segment inside `chain/gno.land/r/tas/evidence/gnomod.toml`. Do not share or paste any mnemonic, password, private key, exported key file, or recovery phrase.

To make a read-only mainnet balance query, use the public address from `gnokey list`:

```powershell
$PublicAddress = Read-Host "Enter the public g1 address shown by gnokey list"
gnokey query "bank/balances/$PublicAddress" -remote "https://rpc.gno.land:443"
```

Mainnet has no faucet, and not every genesis allocation is spendable: check the unlocked `ugnot` balance. If the manifest owner and the wallet address do not match, stop. Do not deploy under another account's address-based namespace.


## 4. Validate the Gno package

Use the official Gno toolchain. The official installer supports Linux and macOS; on Windows, the Gno docs direct users to WSL. If the tools are already installed, check their versions first.

From the package directory:

```bash
gno version
gnokey version
gno fmt ./...
gno lint ./...
gno test ./...
```

Review `git diff` after formatting. Do not deploy unless lint and the realm tests pass. CI runs the pinned Gno toolchain against this package.

## 5. Check mainnet funds and fees

A read-only balance query can confirm whether the signing address has funds:

```bash
gnokey query bank/balances/<YOUR_G1_ADDRESS> -remote https://rpc.gno.land:443
```

Mainnet has no faucet. If the address has no spendable unlocked GNOT, stop here. Do not assume an Onyx faucet balance is usable on mainnet.

Before signing an `addpkg` transaction, inspect the proposed package path, gas, storage deposit, chain ID, and signer in the wallet/CLI. Fee and storage-deposit estimates can change; the example values in generic tutorials are not a quote for this package or current mainnet conditions.

## 6. Deploy only after the preflight passes

The official Gno workflow uses one explicit `addpkg` transaction for the package directory and its `gnomod.toml`. It can also be submitted through the Gno Playground/Gnoweb flow using a compatible wallet such as Adena.

For this project:

1. Open the package directory and confirm the manifest one final time.
2. Select `gnoland-1` / `https://rpc.gno.land:443`.
3. Confirm the signing account matches the address-based namespace.
4. Review the exact package path and the full gas/storage-deposit amount.
5. Sign only in the wallet after checking every field.
6. Save the returned transaction hash, height, signer, chain ID, package path, and deployed source revision.

A wallet approval alone is not confirmation. Wait for the transaction to be included successfully and verify it against the same mainnet RPC.

## 7. Register and independently verify an evidence record

After the package is actually deployed and browsable:

1. Open the realm's Gnoweb page on mainnet.
2. Open its **Actions** tab.
3. Select `Register` and enter the evidence ID and its locally stored SHA-256 fingerprint.
4. Review the signer, realm, network, and transaction details in Adena before approving.
5. Capture the transaction hash and height.
6. Query the transaction inclusion on mainnet.
7. Query `Exists(evidenceID)` and `VerifyFingerprint(evidenceID, fingerprint)` from the deployed realm.
8. Only after the independent realm query returns both expected values should the application record the chain evidence as confirmed.

The transaction-inclusion endpoint in this backend currently accepts a 64-character hexadecimal hash. The Gno CLI may display the transaction hash in base64; convert it locally before calling the endpoint:

```powershell
$txHashBase64 = Read-Host "Paste the TX HASH printed by gnokey"
$txHashHex = [Convert]::ToHexString([Convert]::FromBase64String($txHashBase64)).ToLowerInvariant()
Invoke-RestMethod "http://127.0.0.1:8000/api/chain/transactions/$txHashHex"
```

A successful transaction response still does not prove the realm contains the expected evidence record. The independent `Exists` and `VerifyFingerprint` queries are required.

## Release acceptance checklist

- [ ] Manifest module path matches the signing wallet's address-based namespace.
- [ ] Gno formatter, linter, and realm tests pass.
- [ ] Mainnet RPC reports chain ID `gnoland-1`.
- [ ] Signing account has sufficient spendable, unlocked mainnet GNOT.
- [ ] Package deployment transaction is included successfully on mainnet.
- [ ] Gnoweb page opens at the expected mainnet realm path.
- [ ] A test evidence record is registered with a real SHA-256 digest.
- [ ] Independent realm queries confirm its evidence ID and exact digest.
- [ ] The mainnet Gnoweb URL and realm path are added to the DoraHacks submission.

Until every required chain check is completed, keep the dashboard status as pending/unverified. Do not label a local fingerprint as an on-chain record.
