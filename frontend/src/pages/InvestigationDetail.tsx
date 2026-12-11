import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../services/api'
import { Network, Database, Shield, AlertTriangle } from 'lucide-react'

export default function InvestigationDetail() {
  const { id } = useParams<{ id: string }>()
  const [data, setData] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    api.getInvestigation(id).then(setData).catch((e) => setError(e.message))
  }, [id])

  if (error) return <div className="p-8 text-red-400">{error}</div>
  if (!data) return <div className="p-8 text-slate-500">Loading…</div>

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">{data.title}</h1>
          <p className="text-slate-400 text-sm mt-1 mono">{data.id}</p>
        </div>
        <span className={`badge badge-cyan`}>{data.status}</span>
      </div>

      {data.assessment_summary && (
        <div className="card border-accent-cyan/20">
          <div className="text-xs text-slate-500 uppercase tracking-wide mb-2">AI Assessment</div>
          <p className="text-slate-200 text-sm leading-relaxed">{data.assessment_summary}</p>
          <div className="mt-3 flex items-center gap-4 text-xs text-slate-500">
            <span>Confidence: {data.confidence}%</span>
            {data.assessment_hash && (
              <span className="mono truncate max-w-xs">Hash: {data.assessment_hash}</span>
            )}
          </div>
          <p className="mt-3 text-xs text-amber-500/80">
            AI-generated. Not independently verified fact. Contradictions are preserved, not resolved.
          </p>
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <Link to={`/investigations/${id}/graph`} className="card flex items-center gap-2 text-sm hover:border-slate-600">
          <Network className="w-4 h-4 text-accent-amber" /> Contradiction Graph
        </Link>
        <Link to={`/investigations/${id}/evidence`} className="card flex items-center gap-2 text-sm hover:border-slate-600">
          <Database className="w-4 h-4 text-accent-blue" /> Evidence Vault
        </Link>
      </div>

      <section className="card">
        <h2 className="text-sm font-medium text-white mb-4 flex items-center gap-2">
          <Shield className="w-4 h-4 text-accent-cyan" /> Agent Timeline
        </h2>
        <div className="space-y-3">
          {(data.agent_events || []).map((e: any) => (
            <div key={e.id} className="flex gap-3 text-sm">
              <span className="text-slate-600 mono text-xs w-36 shrink-0">
                {new Date(e.created_at).toLocaleTimeString()}
              </span>
              <span className="text-accent-cyan w-28 shrink-0">{e.agent_name}</span>
              <span className="text-slate-300">{e.message}</span>
            </div>
          ))}
          {!(data.agent_events || []).length && (
            <p className="text-slate-500 text-sm">No agent events yet. Run the investigation.</p>
          )}
        </div>
      </section>

      <section className="card">
        <h2 className="text-sm font-medium text-white mb-4">Extracted Claims</h2>
        <div className="space-y-3">
          {(data.claims || []).map((c: any) => (
            <div key={c.id} className="border-l-2 border-slate-700 pl-3">
              <p className="text-sm text-slate-200">{c.text}</p>
              <div className="text-xs text-slate-500 mt-1 mono">
                conf {c.confidence}% · {c.id}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="card">
        <h2 className="text-sm font-medium text-white mb-4 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-accent-amber" /> Contradictions
        </h2>
        {(data.contradictions || []).length === 0 ? (
          <p className="text-slate-500 text-sm">None detected.</p>
        ) : (
          <div className="space-y-3">
            {(data.contradictions || []).map((cx: any) => (
              <div key={cx.id} className="bg-navy-900 rounded-lg p-3 border border-amber-900/30">
                <div className="flex items-center gap-2 mb-1">
                  <span className="badge badge-amber">{cx.contradiction_type}</span>
                  <span className="text-xs text-slate-500">{cx.confidence}% conf</span>
                </div>
                <p className="text-sm text-slate-300">{cx.explanation}</p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
