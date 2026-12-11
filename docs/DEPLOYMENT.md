# Deployment Guide

## Gno realm

1. Install toolchain: `curl -fsSL https://raw.githubusercontent.com/gnolang/gno/master/misc/install.sh | sh`
2. `cd chain/tas && gno test .`
3. Create key: `gnokey add tas-deployer`
4. Fund testnet address at https://faucet.gno.land
5. Deploy testnet (see README for full `maketx addpkg` command)
6. Deploy mainnet with same key if funded (chain ID `gnoland-1`, RPC `https://rpc.gno.land`)
7. Set `GNO_REALM_PATH` to the deployed path

## Backend

```powershell
pip install -r requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## Frontend

```powershell
cd frontend
npm install
npm run build
# serve dist/ behind any static host or nginx
```

## Verification checklist

- [ ] `gno test` green  
- [ ] `pytest` green  
- [ ] Frontend `npm run build` succeeds  
- [ ] Testnet realm visible on gnoweb  
- [ ] Mainnet realm visible on https://gno.land  
- [ ] DoraHacks submission includes mainnet path + gnoweb URL  
