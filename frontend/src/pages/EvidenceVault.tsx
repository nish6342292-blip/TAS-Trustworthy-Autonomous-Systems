import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../services/api'
import type { Evidence } from '../types'
import { CheckCircle2, XCircle } from 'lucide-react'

export default function EvidenceVault() {
  const { id } = useParams<{ id: string }>()
  const [rows, setRows] = useState<Evidence[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    api.getEvidence(id).then(setRows).catch((e) => setError(e.message))
  }, [id])

  if (error) return <div className="p-8 text-red-400">{error}</div>

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-6">
      <div>
        <Link to={`/investigations/${id}`} className="text-xs text-accent-cyan hover:underline">← Back</Link>
        <h1 className="text-2xl font-semibold text-white">Evidence Vault</h1>
        <p className="text-slate-400 text-sm mt-1">SHA-256 fingerprints · off-chain content · on-chain hashes</p>
      </div>

      {rows.length === 0 ? (
        <div className="card text-slate-500 text-sm">No evidence registered.</div>
      ) : (
        <div className="space-y-3">
          {rows.map((e) => (
            <div key={e.id} className="card space-y-2">
              <div className="flex items-center justify-between">
                <span className="mono text-xs text-slate-500">{e.id}</span>
                {e.integrity_ok ? (
                  <span className="badge badge-green flex items-center gap-1"><CheckCircle2 className="w-3 h-3" /> Integrity OK</span>
                ) : (
                  <span className="badge badge-red flex items-center gap-1"><XCircle className="w-3 h-3" /> Tampered</span>
                )}
              </div>
              <div className="text-sm text-slate-300">
                <span className="text-slate-500">Source:</span> {e.source_ref || '—'}
              </div>
              <div className="mono text-xs text-accent-cyan break-all">
                SHA-256: {e.content_hash}
              </div>
              {e.content_preview && (
                <p className="text-xs text-slate-500 border-t border-slate-800 pt-2">{e.content_preview}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
