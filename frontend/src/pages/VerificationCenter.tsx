import { useEffect, useState } from 'react'
import { api } from '../services/api'
import type { Investigation } from '../types'

export default function VerificationCenter() {
  const [list, setList] = useState<Investigation[]>([])
  const [selected, setSelected] = useState('')
  const [assessmentId, setAssessmentId] = useState('')
  const [reviewer, setReviewer] = useState('')
  const [verdict, setVerdict] = useState('agree')
  const [comment, setComment] = useState('')
  const [msg, setMsg] = useState<string | null>(null)

  useEffect(() => {
    api.listInvestigations().then(setList).catch(() => {})
  }, [])

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setMsg(null)
    try {
      await api.verify(selected, {
        assessment_id: assessmentId || 'manual',
        reviewer,
        verdict,
        comment,
      })
      setMsg('Verification recorded. On-chain submission requires wallet signature.')
    } catch (err: any) {
      setMsg(err.message)
    }
  }

  return (
    <div className="p-8 max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Verification Center</h1>
        <p className="text-slate-400 text-sm mt-1">
          Independent review. You cannot verify your own assessment. Blind review supported.
        </p>
      </div>

      <form onSubmit={submit} className="card space-y-4">
        <div>
          <label className="text-xs text-slate-400 uppercase">Investigation</label>
          <select
            required
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
            className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm"
          >
            <option value="">Select…</option>
            {list.map((i) => (
              <option key={i.id} value={i.id}>{i.title}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-400 uppercase">Assessment ID</label>
          <input value={assessmentId} onChange={(e) => setAssessmentId(e.target.value)}
            className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm mono"
            placeholder="as_…" />
        </div>
        <div>
          <label className="text-xs text-slate-400 uppercase">Reviewer address</label>
          <input required value={reviewer} onChange={(e) => setReviewer(e.target.value)}
            className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm mono"
            placeholder="g1…" />
        </div>
        <div>
          <label className="text-xs text-slate-400 uppercase">Verdict</label>
          <select value={verdict} onChange={(e) => setVerdict(e.target.value)}
            className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm">
            <option value="agree">Agree</option>
            <option value="disagree">Disagree</option>
            <option value="partial">Partial</option>
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-400 uppercase">Comment</label>
          <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={3}
            className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm" />
        </div>
        <button type="submit"
          className="px-4 py-2 bg-accent-green/20 text-accent-green border border-accent-green/40 rounded-lg text-sm">
          Submit Verification
        </button>
        {msg && <p className="text-sm text-slate-400">{msg}</p>}
      </form>
    </div>
  )
}
