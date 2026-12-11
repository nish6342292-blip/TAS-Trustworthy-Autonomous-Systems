import { useEffect, useState } from 'react'
import { api } from '../services/api'
import type { BlockchainStatus } from '../types'
import { Link2 } from 'lucide-react'

export default function OnChainExplorer() {
  const [status, setStatus] = useState<BlockchainStatus | null>(null)

  useEffect(() => {
    api.blockchainStatus().then(setStatus).catch(() => {})
  }, [])

  return (
    <div className="p-8 max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">On-chain Explorer</h1>
        <p className="text-slate-400 text-sm mt-1">
          Gno.land realm status. Transactions prove submission and provenance — not claim truth.
        </p>
      </div>

      <div className="card space-y-4">
        <div className="flex items-center gap-3">
          <Link2 className="w-6 h-6 text-accent-cyan" />
          <div>
            <div className="font-medium text-white">Network Status</div>
            <div className={`text-sm ${status?.connected ? 'text-accent-green' : 'text-accent-amber'}`}>
              {status?.message || 'Loading…'}
            </div>
          </div>
        </div>
        <dl className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <dt className="text-slate-500 text-xs uppercase">Network</dt>
            <dd className="text-white">{status?.network || '—'}</dd>
          </div>
          <div>
            <dt className="text-slate-500 text-xs uppercase">Chain ID</dt>
            <dd className="mono text-white">{status?.chain_id || '—'}</dd>
          </div>
          <div>
            <dt className="text-slate-500 text-xs uppercase">RPC</dt>
            <dd className="mono text-xs text-slate-300 break-all">{status?.rpc || '—'}</dd>
          </div>
          <div>
            <dt className="text-slate-500 text-xs uppercase">Realm Path</dt>
            <dd className="mono text-xs text-accent-cyan break-all">{status?.realm_path || '—'}</dd>
          </div>
        </dl>
      </div>

      <div className="card text-sm text-slate-400 space-y-2">
        <p className="font-medium text-slate-300">Deployment notes</p>
        <ul className="list-disc list-inside space-y-1 text-xs">
          <li>Realm source: <code className="mono text-accent-cyan">chain/tas/tas.gno</code></li>
          <li>Local tests: <code className="mono">gno test ./chain/tas</code></li>
          <li>Testnet deploy via <code className="mono">gnokey maketx addpkg</code></li>
          <li>Mainnet: RPC https://rpc.gno.land · chain ID gnoland-1</li>
          <li>Wallet: Adena for browser signing; never expose private keys</li>
        </ul>
      </div>
    </div>
  )
}
