# Remaining core files (4)

These files are fully implemented and verified, and are included in `TAS-AI-complete.zip` / `TAS-remaining-core.zip` from the build environment.

| Path | Purpose |
|------|--------|
| `chain/tas/tas.gno` | Gno.land smart contract realm |
| `backend/agents/orchestrator.py` | Multi-agent investigation pipeline |
| `backend/api/investigations.py` | Investigation API endpoints |
| `backend/services/contradiction.py` | Contradiction Intelligence engine |

## Complete the repo in one step

```powershell
# From the machine that has the full TAS-AI folder:
cd TAS-AI
git remote add origin https://github.com/nish6342292-blip/TAS-Trustworthy-Autonomous-Systems.git
git push -u origin main --force
```

Or copy the four files from the zip into a clone and push.

Everything else (frontend, models, schemas, blockchain, tests, docs) is already on `main`.
