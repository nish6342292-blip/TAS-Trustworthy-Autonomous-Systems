import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../services/api'
import { Loader2, Play } from 'lucide-react'

export default function NewInvestigation() {
  const nav = useNavigate()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [question, setQuestion] = useState('')
  const [category, setCategory] = useState('general')
  const [evidenceA, setEvidenceA] = useState('')
  const [evidenceB, setEvidenceB] = useState('')
  const [sourceA, setSourceA] = useState('')
  const [sourceB, setSourceB] = useState('')
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setRunning(true)
    try {
      const texts = [evidenceA, evidenceB].filter(Boolean)
      const sources = [sourceA, sourceB].filter(Boolean)
      const inv = await api.createInvestigation({
        title,
        description,
        research_question: question,
        category,
        evidence_texts: texts.length ? texts : undefined,
        source_refs: sources.length ? sources : undefined,
      })
      await api.runInvestigation(inv.id)
      nav(`/investigations/${inv.id}`)
    } catch (err: any) {
      setError(err.message || 'Failed')
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <h1 className="text-2xl font-semibold text-white mb-1">New Investigation</h1>
      <p className="text-slate-400 text-sm mb-8">
        Submit conflicting sources. Agents will extract claims, detect contradictions, and produce an explainable assessment.
      </p>

      <form onSubmit={submit} className="space-y-6">
        <div className="card space-y-4">
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wide">Title</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent-cyan"
              placeholder="e.g. Central Bridge Closure Dispute"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wide">Research Question</label>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent-cyan"
              placeholder="Is the bridge currently closed?"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wide">Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={2}
              className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent-cyan"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wide">Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm"
            >
              <option value="general">General</option>
              <option value="infrastructure">Infrastructure</option>
              <option value="news">News / Media</option>
              <option value="science">Science</option>
              <option value="governance">Governance</option>
            </select>
          </div>
        </div>

        <div className="card space-y-4">
          <h2 className="text-sm font-medium text-white">Evidence Sources (conflicting preferred)</h2>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-slate-400">Source A URL / ref</label>
              <input value={sourceA} onChange={(e) => setSourceA(e.target.value)}
                className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm" placeholder="https://…" />
              <label className="text-xs text-slate-400 mt-3 block">Source A text</label>
              <textarea value={evidenceA} onChange={(e) => setEvidenceA(e.target.value)} rows={4}
                className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm"
                placeholder="Official notice: The bridge is closed as of 2026-12-01…" />
            </div>
            <div>
              <label className="text-xs text-slate-400">Source B URL / ref</label>
              <input value={sourceB} onChange={(e) => setSourceB(e.target.value)}
                className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm" placeholder="https://…" />
              <label className="text-xs text-slate-400 mt-3 block">Source B text</label>
              <textarea value={evidenceB} onChange={(e) => setEvidenceB(e.target.value)} rows={4}
                className="mt-1 w-full bg-navy-900 border border-slate-700 rounded-lg px-3 py-2 text-sm"
                placeholder="Local news: The bridge reopened on 2026-12-05…" />
            </div>
          </div>
        </div>

        {error && <div className="text-red-400 text-sm">{error}</div>}

        <button
          type="submit"
          disabled={running || !title}
          className="flex items-center gap-2 px-5 py-2.5 bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/40 rounded-lg text-sm font-medium hover:bg-accent-cyan/30 disabled:opacity-50"
        >
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          {running ? 'Running agents…' : 'Investigate'}
        </button>
      </form>
    </div>
  )
}
