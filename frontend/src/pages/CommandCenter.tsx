import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import type { AnalyticsOverview, Investigation, BlockchainStatus } from '../types'
import { FileSearch, Database, AlertTriangle, ShieldCheck, Link2, Activity } from 'lucide-react'

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    open: 'badge-slate',
    assessed: 'badge-cyan',
    verified: 'badge-green',
    disputed: 'badge-red',
    resolved: 'badge-green',
  }
  return <span className={`badge ${map[status] || 'badge-slate'}`}>{status}</span>
}

export default function CommandCenter() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null)
  const [investigations, setInvestigations] = useState<Investigation[]>([])
  const [chain, setChain] = useState<BlockchainStatus | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.overview(), api.listInvestigations(), api.blockchainStatus()])
      .then(([o, inv, c]) => {
        setOverview(o)
        setInvestigations(inv)
        setChain(c)
      })
      .catch((e) => setError(e.message))
  }, [])

  const stats = [
    { label: 'Investigations', value: overview?.total_investigations ?? '—', icon: FileSearch, color: 'text-accent-cyan' },
    { label: 'Evidence', value: overview?.total_evidence ?? '—', icon: Database, color: 'text-accent-blue' },
    { label: 'Contradictions', value: overview?.total_contradictions ?? '—', icon: AlertTriangle, color: 'text-accent-amber' },
    { label: 'Verified', value: overview?.verified_investigations ?? '—', icon: ShieldCheck, color: 'text-accent-green' },
  ]

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-8">
      <header>
        <h1 className="text-2xl font-semibold text-white">Command Center</h1>
        <p className="text-slate-400 text-sm mt-1">
          Decentralized AI investigation protocol — contradiction intelligence & on-chain provenance
        </p>
      </header>

      {error && (
        <div className="card border-red-900/50 text-red-400 text-sm">
          Backend unreachable: {error}. Start the API with <code className="mono">uvicorn backend.main:app --reload</code>
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card flex items-center gap-4">
            <Icon className={`w-8 h-8 ${color}`} />
            <div>
              <div className="text-2xl font-semibold text-white">{value}</div>
              <div className="text-xs text-slate-500 uppercase tracking-wide">{label}</div>
            </div>
          </div>
        ))}
      </div>

      <div className="card flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link2 className="w-5 h-5 text-accent-cyan" />
          <div>
            <div className="text-sm font-medium text-white">Gno.land Connection</div>
            <div className="text-xs text-slate-500 mono">
              {chain?.realm_path || '…'} · {chain?.chain_id || '…'}
            </div>
          </div>
        </div>
        <span className={`badge ${chain?.connected ? 'badge-green' : 'badge-amber'}`}>
          {chain?.connected ? 'Connected' : chain?.message || 'Checking…'}
        </span>
      </div>

      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-medium text-white">Recent Investigations</h2>
          <Link to="/new" className="text-sm text-accent-cyan hover:underline">
            + New Investigation
          </Link>
        </div>
        {investigations.length === 0 ? (
          <div className="card text-slate-500 text-sm text-center py-10">
            No investigations yet. Create one to run the multi-agent pipeline.
          </div>
        ) : (
          <div className="space-y-2">
            {investigations.map((inv) => (
              <Link
                key={inv.id}
                to={`/investigations/${inv.id}`}
                className="card flex items-center justify-between hover:border-slate-600 transition-colors block"
              >
                <div>
                  <div className="font-medium text-white">{inv.title}</div>
                  <div className="text-xs text-slate-500 mt-1 mono">
                    {inv.id} · {inv.claim_count} claims · {inv.contradiction_count} contradictions
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  {inv.confidence > 0 && (
                    <span className="text-xs text-slate-400">{inv.confidence}% conf</span>
                  )}
                  <StatusBadge status={inv.status} />
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
