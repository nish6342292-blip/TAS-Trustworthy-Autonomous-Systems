import { Component, lazy, Suspense, useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import {
  Activity, AlertCircle, CheckCircle2, Database, ExternalLink, FileCheck2,
  Fingerprint, LoaderCircle, Network, RefreshCw, Search, ShieldCheck,
  Plus, ArrowUpRight, Sparkles, Wallet, RadioTower, Cpu
} from 'lucide-react'
import './App.css'
import { inspectAdena, type AdenaSnapshot } from './integrations/adena'

const IntelligenceScene = lazy(() => import('./IntelligenceScene'))
const OperationalMap = lazy(() => import('./OperationalMap'))

type Page = 'overview' | 'research' | 'investigations' | 'evidence'
type Source = {
  title?: string
  url: string
  snippet?: string
  content?: string
  retrieval_status?: string
  error?: string | null
  provider?: string
  source_id?: string
  relevance_score?: number
  relevance_reason?: string
  source_type?: string
  canonical_url?: string
  retrieved_at?: string
  content_sha256?: string
}
type ResearchResult = {
  status?: string
  question?: string
  search_result_count?: number
  source_count?: number
  retrieved_source_count?: number
  sources?: Source[]
  findings?: Array<{ source_title?: string; source_url?: string; finding?: string }>
  errors?: string[]
}
type Investigation = {
  investigation_id: string
  title: string
  research_question: string
  status: string
  created_at?: string
}
type AgentHealth = { status?: string; agents?: Record<string, string> }
type ChainHealth = { configured?: boolean; reachable?: boolean; chain_id?: string | null; writes_enabled?: boolean; message?: string; realm_submission?: string }
type Evidence = {
  evidence_id: string
  investigation_id: string
  claim: string
  source_url: string
  reliability: string
  fingerprint?: string | null
  chain_status?: string
  chain_tx_hash?: string | null
  created_at?: string
}

class SceneErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (this.state.failed) {
      return <div className="scene-fallback" role="status">
        <div className="scene-fallback-core"><ShieldCheck size={34} /></div>
        <strong>INTELLIGENCE CORE</strong>
        <span>3D visualization unavailable · command centre remains operational</span>
      </div>
    }
    return this.props.children
  }
}

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data)
    throw new Error(detail || `Request failed (${response.status})`)
  }
  return data as T
}

function App() {
  const [page, setPage] = useState<Page>('overview')
  const [status, setStatus] = useState('CHECKING')
  const [walletStatus, setWalletStatus] = useState<AdenaSnapshot | null>(null)
  const [agentHealth, setAgentHealth] = useState<AgentHealth | null>(null)
  const [chainHealth, setChainHealth] = useState<ChainHealth | null>(null)
  const [walletBusy, setWalletBusy] = useState(false)
  const [investigations, setInvestigations] = useState<Investigation[]>([])
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [question, setQuestion] = useState('')
  const [research, setResearch] = useState<ResearchResult | null>(null)
  const [analysis, setAnalysis] = useState<{ provider?: string; model?: string | null; is_ai_generated?: boolean; analysis_status?: string; summary?: string; claims?: Array<{ claim: string; source_ids: string[]; stance: string; explanation: string }>; limitations?: string[] } | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [busy, setBusy] = useState(false)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  async function inspectWallet() {
    setWalletBusy(true)
    try {
      setWalletStatus(await inspectAdena())
    } finally {
      setWalletBusy(false)
    }
  }

  const refresh = useCallback(async () => {
    try {
      const [health, items, agents, chain] = await Promise.all([
        api<{ status: string }>('/health'),
        api<Investigation[]>('/api/investigations'),
        api<AgentHealth>('/api/agents/status').catch(() => null),
        api<ChainHealth>('/api/chain/status').catch(() => null),
      ])
      setAgentHealth(agents)
      setChainHealth(chain)
      setStatus(health.status === 'ok' ? 'ONLINE' : 'OFFLINE')
      setInvestigations(Array.isArray(items) ? items : [])
      const evidenceGroups = await Promise.all(
        (Array.isArray(items) ? items : []).map(item =>
          api<Evidence[]>(`/api/investigations/${encodeURIComponent(item.investigation_id)}/evidence`)
            .catch(() => [])
        )
      )
      setEvidence(evidenceGroups.flat())
    } catch {
      setStatus('OFFLINE')
    }
  }, [])

  useEffect(() => {
    // Defer the initial fetch so the effect synchronizes with the API asynchronously.
    void Promise.resolve().then(() => refresh())
    const timer = window.setInterval(() => void refresh(), 15000)
    return () => window.clearInterval(timer)
  }, [refresh])

  async function runResearch(event: React.FormEvent) {
    event.preventDefault()
    if (question.trim().length < 5) return
    setBusy(true)
    setError('')
    setNotice('')
    setResearch(null)
    setAnalysis(null)
    try {
      const result = await api<ResearchResult>('/api/research', {
        method: 'POST',
        body: JSON.stringify({ question: question.trim() }),
      })
      setResearch(result)
      if (!result.sources?.length) setNotice('Research completed, but no source pages were retrieved. Review the error details below.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Research request failed.')
    } finally {
      setBusy(false)
    }
  }

  async function runAnalysis() {
    if (!research || analyzing) return
    setAnalyzing(true)
    setError('')
    try {
      const result = await api<NonNullable<typeof analysis>>('/api/analysis', {
        method: 'POST',
        body: JSON.stringify({ question: research.question || question, sources: research.sources || [] }),
      })
      setAnalysis(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis request failed.')
    } finally {
      setAnalyzing(false)
    }
  }

  async function saveResearch() {
    if (!research || saving) return
    const usable = (research.sources || []).filter(source =>
      source.url && source.retrieval_status === 'success' && (source.content || '').trim().length >= 5
    )
    if (!usable.length) {
      setError('No successfully retrieved source text is available to save. Run a new research query first.')
      return
    }
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const investigationId = `TAS-${new Date().toISOString().replace(/[-:.TZ]/g, '').slice(0, 14)}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`
      await api('/api/investigations', {
        method: 'POST',
        body: JSON.stringify({
          investigation_id: investigationId,
          title: research.question || question,
          research_question: research.question || question,
        }),
      })
      let saved = 0
      for (const source of usable.slice(0, 5)) {
        const claimCandidate = (source.snippet || source.title || research.question || question).slice(0, 3000)
        const claim = claimCandidate.length >= 5
          ? claimCandidate
          : ('Research source for: ' + (research.question || question)).slice(0, 3000)
        const sourceText = (source.content || source.snippet || '').slice(0, 10000)
        const created = await api<{ evidence_id: string }>('/api/evidence', {
          method: 'POST',
          body: JSON.stringify({
            investigation_id: investigationId,
            claim,
            source_url: source.url,
            source_text: sourceText,
          }),
        })
        await api('/api/verification', {
          method: 'POST',
          body: JSON.stringify({
            evidence: {
              evidence_id: created.evidence_id,
              investigation_id: investigationId,
              claim,
              source_url: source.url,
              source_text: sourceText,
            },
          }),
        })
        saved += 1
      }
      setNotice(`Saved investigation ${investigationId} with ${saved} source record(s) and SHA-256 fingerprints in the local database.`)
      await refresh()
      setPage('evidence')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save this research.')
      await refresh()
    } finally {
      setSaving(false)
    }
  }

  const sourceCount = research?.sources?.length || 0
  const verifiedCount = evidence.filter(item => Boolean(item.fingerprint)).length
  const activeTitle = {
    overview: 'OVERVIEW',
    research: 'RESEARCH WORKSPACE',
    investigations: 'INVESTIGATION RECORDS',
    evidence: 'EVIDENCE REGISTRY',
  }[page]

  const nav = [
    { id: 'overview' as Page, label: 'Overview', icon: Activity },
    { id: 'research' as Page, label: 'Research', icon: Search },
    { id: 'investigations' as Page, label: 'Investigations', icon: Network },
    { id: 'evidence' as Page, label: 'Evidence registry', icon: Database },
  ]

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><ShieldCheck size={28} /><span>TAS<span className="accent">.</span></span></div>
        <p className="side-label">INTELLIGENCE NETWORK</p>
        <nav className="side-nav">
          {nav.map(item => {
            const Icon = item.icon
            return <button key={item.id} className={`side-link ${page === item.id ? 'active' : ''}`} onClick={() => { setPage(item.id); setError(''); setNotice('') }}>
              <Icon size={17} />{item.label}
            </button>
          })}
        </nav>
        <div className="side-status"><span className={status === 'ONLINE' ? 'status-dot online' : 'status-dot'} /> LOCAL DEVELOPMENT · {status}</div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <span>COMMAND CENTRE / {activeTitle}</span>
          <div className="topbar-actions"><button className="refresh" onClick={() => void inspectWallet()} disabled={walletBusy}><Wallet size={15} /> {walletBusy ? "Checking wallet..." : walletStatus?.connected ? "Wallet ready" : "Check Adena"}</button><button className="refresh" onClick={() => void refresh()}><RefreshCw size={15} /> Refresh data</button></div>
        </header>
        <div className="content">
          {walletStatus && <div className="notice"><Wallet size={16} /><span>{walletStatus.error || (walletStatus.connected ? `Adena detected · ${walletStatus.address} · ${walletStatus.networkName || walletStatus.chainId || "network unknown"}. Read-only status; no transaction has been submitted.` : "Adena is available but no connected account was returned.")}</span></div>}
          <section className="intro">
            <p className="eyebrow">AUTONOMOUS INTELLIGENCE PLATFORM</p>
            <h1>Trust, verified<span className="accent">.</span></h1>
            <p>Research intelligence. Evidence integrity. Transparent verification.</p>
          </section>

          {notice && <div className="notice"><CheckCircle2 size={17} /> <span>{notice}</span></div>}
          {error && <div className="alert"><AlertCircle size={17} /> <span>{error}</span></div>}

          {page === 'overview' && <>
            <section className="hero hero-command">
              <div className="hero-text">
                <p className="eyebrow">TAS INTELLIGENCE CORE</p>
                <h2>From information<br />to <span className="accent">verifiable evidence.</span></h2>
                <p>Coordinate research agents, preserve source material and create integrity fingerprints that can be independently checked.</p>
                <button className="primary-button" onClick={() => setPage('research')}><Sparkles size={16} /> Start an investigation <ArrowUpRight size={15} /></button>
                <div className="hero-tag"><span className="status-dot online" /> RESEARCH + INTEGRITY PIPELINE</div>
              </div>
              <div className="scene"><div className="scene-grid" /><div className="scene-orbit-label scene-label-top"><span className="scene-pulse" /> INTELLIGENCE CORE <b>01</b></div><SceneErrorBoundary><Suspense fallback={<div className="scene-fallback"><div className="scene-fallback-core"><LoaderCircle className="spin" size={30} /></div><strong>INITIALIZING INTELLIGENCE CORE</strong><span>Loading 3D visualization…</span></div>}><IntelligenceScene /></Suspense></SceneErrorBoundary><div className="scene-orbit-label scene-label-bottom"><span>ENCRYPTED SIGNAL</span><i /> <span>LIVE VISUALIZATION</span></div></div>
            </section>
            <section className="metrics">
              <Metric label="BACKEND STATUS" value={status} detail="FastAPI connectivity" good={status === 'ONLINE'} />
              <Metric label="INVESTIGATIONS" value={String(investigations.length)} detail="Local database records" />
              <Metric label="FINGERPRINTED" value={String(verifiedCount)} detail="SHA-256 records in local DB" />
            </section>
            <section className="workflow-rail" aria-label="TAS evidence workflow">
              <div className="workflow-heading"><span className="eyebrow">OPERATIONAL PIPELINE</span><span className="workflow-live"><i /> SYSTEM FLOW</span></div>
              <div className="workflow-steps">
                <div className="workflow-step"><span className="workflow-icon"><Search size={16} /></span><div><b>01 / RESEARCH</b><small>Discover public sources</small></div></div>
                <span className="workflow-connector" />
                <div className="workflow-step"><span className="workflow-icon"><Network size={16} /></span><div><b>02 / ANALYZE</b><small>Review source material</small></div></div>
                <span className="workflow-connector" />
                <div className="workflow-step"><span className="workflow-icon"><Fingerprint size={16} /></span><div><b>03 / PRESERVE</b><small>Fingerprint evidence</small></div></div>
                <span className="workflow-connector" />
                <div className="workflow-step"><span className="workflow-icon"><ShieldCheck size={16} /></span><div><b>04 / VERIFY</b><small>Check integrity status</small></div></div>
              </div>
            </section>
            <section className="ops-grid">
              <div className="panel ops-map-panel">
                <div className="ops-panel-heading">
                  <div><p className="eyebrow">SPATIAL INTELLIGENCE / ANTIGRAVITY FIELD</p><h2>Signal topology</h2><p className="muted">An animated 3D view of the research-to-evidence network. Nodes represent system stages, not live geographic locations.</p></div>
                  <span className="ops-live"><i /> VISUALIZER ACTIVE</span>
                </div>
                <div className="operational-map">
                  <SceneErrorBoundary><Suspense fallback={<div className="map-loading"><LoaderCircle className="spin" size={20} /> INITIALIZING SPATIAL FIELD</div>}><OperationalMap /></Suspense></SceneErrorBoundary>
                  <div className="map-overlay map-overlay-top"><span>NETWORK LAYER</span><b>01 — 07</b></div>
                  <div className="map-overlay map-overlay-bottom"><span>AGENT NODES</span><b>SCHEMATIC / NOT GEOLOCATION</b></div>
                </div>
                <div className="map-legend"><span><i className="legend-dot cyan" /> Research</span><span><i className="legend-dot blue" /> Evidence</span><span><i className="legend-dot violet" /> Verification</span></div>
              </div>
              <div className="panel telemetry-panel">
                <div className="ops-panel-heading"><div><p className="eyebrow">MISSION TELEMETRY</p><h2>Workflow tracker</h2><p className="muted">Status from the TAS API, refreshed with dashboard data.</p></div><RadioTower size={21} /></div>
                <div className="tracker-list">
                  <TrackerRow number="01" title="Research discovery" detail="Search and retrieve sources" state={agentHealth?.agents?.research || 'checking'} />
                  <TrackerRow number="02" title="Evidence preservation" detail="Store source records" state={agentHealth?.agents?.evidence || 'checking'} />
                  <TrackerRow number="03" title="Contradiction review" detail="Compare claims" state={agentHealth?.agents?.contradiction || 'checking'} />
                  <TrackerRow number="04" title="Integrity verification" detail="Recompute SHA-256" state={agentHealth?.agents?.verification || 'checking'} />
                </div>
                <div className="chain-telemetry">
                  <div><span className="eyebrow">GNO NETWORK</span><strong>{chainHealth?.reachable ? (chainHealth.chain_id || 'RPC REACHABLE') : 'NOT CONNECTED'}</strong></div>
                  <span className={chainHealth?.reachable ? 'telemetry-state ready' : 'telemetry-state pending'}>{chainHealth?.reachable ? 'READ ONLY' : 'PENDING'}</span>
                  <small>{chainHealth?.message || 'Waiting for RPC configuration. No transaction has been submitted.'}</small>
                </div>
              </div>
            </section>
            <section className="panel stack-panel">
              <div className="ops-panel-heading"><div><p className="eyebrow">ENGINEERING STACK</p><h2>Built for verifiable intelligence</h2><p className="muted">Runtime technologies are separated from optional native extensions.</p></div><Cpu size={22} /></div>
              <div className="stack-grid">
                <StackTile name="React + TypeScript" layer="INTERACTIVE UI" status="ACTIVE" />
                <StackTile name="Three.js / WebGL" layer="3D SPATIAL ENGINE" status="ACTIVE" />
                <StackTile name="HTML5 + CSS" layer="PRESENTATION" status="ACTIVE" />
                <StackTile name="Python + FastAPI" layer="AGENT API" status="ACTIVE" />
                <StackTile name="Gno / Gno.land" layer="SMART CONTRACT REALM" status="INTEGRATION PENDING" />
                <StackTile name="Go · C · C++" layer="OPTIONAL NATIVE ADAPTERS" status="NOT IN RUNTIME" />
              </div>
            </section>
            <section className="panel split-panel">
              <div><p className="eyebrow">SYSTEM INTEGRITY</p><h2>Local records are not on-chain records.</h2><p className="muted">TAS currently stores investigations and fingerprints in its local SQLite database. A blockchain status is only confirmed after a successful wallet transaction and an independent Gno.land query.</p></div>
              <div className="chain-state"><span className="chain-indicator" /> <strong>CHAIN SUBMISSION</strong><b>NOT VERIFIED</b><small>Wallet submission is a separate step.</small></div>
            </section>
          </>}

          {page === 'research' && <section className="panel">
            <div className="section-heading"><div><p className="eyebrow">AGENT WORKFLOW</p><h2>Research console</h2><p className="muted">Search public sources and retrieve readable source material for review.</p></div><Search size={22} /></div>
            <form onSubmit={runResearch} className="stack-form">
              <label htmlFor="question">RESEARCH QUESTION</label>
              <textarea id="question" value={question} onChange={event => setQuestion(event.target.value)} placeholder="Enter a claim or question for TAS to investigate..." minLength={5} maxLength={2000} />
              <div className="form-footer"><span className="muted">{question.length}/2000 characters</span><button className="primary-button" disabled={busy || question.trim().length < 5}>{busy ? <><LoaderCircle className="spin" size={16} /> Researching...</> : <><Search size={16} /> Run research</>}</button></div>
            </form>
            {research && <div className="research-output">
              <div className="result-heading"><div><p className="eyebrow">RESEARCH RESULT</p><h3>{research.status || 'Completed'}</h3></div><span className="result-count">{research.retrieved_source_count ?? 0} / {research.source_count ?? sourceCount} retrieved</span></div>
              <p className="research-question">{research.question}</p>
              <div className="mini-metrics"><span>Search results <b>{research.search_result_count ?? 0}</b></span><span>Sources found <b>{sourceCount}</b></span><span>Pages retrieved <b>{research.retrieved_source_count ?? 0}</b></span></div>
              {(research.sources || []).map((source, index) => <article className="source-card" key={source.url + index}>
                <div className="source-top"><span className={source.retrieval_status === 'success' ? 'source-state success' : 'source-state'}>{source.retrieval_status || 'unknown'}</span><span className="muted">SOURCE {String(index + 1).padStart(2, '0')}</span></div>
                <h4>{source.title || 'Untitled source'}</h4>
                <a href={source.url} target="_blank" rel="noreferrer">{source.url} <ExternalLink size={13} /></a>
                <p>{source.snippet || source.content?.slice(0, 420) || source.error || 'No readable source text was returned.'}</p>
                {source.relevance_score !== undefined && <small className="muted">Relevance: {(source.relevance_score * 100).toFixed(1)}% · {source.source_type || 'unknown source type'} · {source.relevance_reason || 'heuristic score'}</small>}
                {source.error && <small className="error-text">{source.error}</small>}
              </article>)}
              <div className="save-row"><p className="muted">Run optional AI-assisted analysis. Model output is advisory and must cite retrieved source IDs.</p><button className="secondary-button" onClick={() => void runAnalysis()} disabled={analyzing || !(research.sources || []).some(item => item.retrieval_status === 'success')}>{analyzing ? <><LoaderCircle className="spin" size={16} /> Analyzing...</> : <><Sparkles size={16} /> Analyze sources</>}</button></div>
              {analysis && <article className="source-card"><div className="source-top"><span className="source-state success">{analysis.analysis_status || 'analysis'}</span><span className="muted">{analysis.provider || 'analysis provider'}{analysis.model ? ` · ${analysis.model}` : ''}</span></div><h4>Evidence analysis (advisory)</h4><p>{analysis.summary}</p>{analysis.claims?.map((claim, i) => <div key={i}><strong>{claim.stance.toUpperCase()}</strong><p>{claim.claim}</p><small className="muted">Sources: {claim.source_ids.join(', ') || 'none'} · {claim.explanation}</small></div>)}{analysis.limitations?.map((item, i) => <small className="error-text" key={i}>{item}</small>)}</article>}
              {!!research.errors?.length && <details className="error-details"><summary>Research warnings ({research.errors.length})</summary><ul>{research.errors.map((item, i) => <li key={i}>{item}</li>)}</ul></details>}
              <div className="save-row"><p className="muted">Save successful source pages as a local investigation and generate SHA-256 fingerprints.</p><button className="primary-button" onClick={() => void saveResearch()} disabled={saving || !(research.sources || []).some(item => item.retrieval_status === 'success' && item.content)}>{saving ? <><LoaderCircle className="spin" size={16} /> Saving evidence...</> : <><FileCheck2 size={16} /> Save investigation + fingerprint</>}</button></div>
            </div>}
          </section>}

          {page === 'investigations' && <section className="panel">
            <div className="section-heading"><div><p className="eyebrow">LOCAL DATABASE</p><h2>Investigations</h2><p className="muted">Research sessions stored by this TAS instance.</p></div><Network size={22} /></div>
            {investigations.length ? <div className="table-wrap"><table><thead><tr><th>INVESTIGATION</th><th>RESEARCH QUESTION</th><th>STATUS</th><th>CREATED</th></tr></thead><tbody>
              {investigations.map(item => <tr key={item.investigation_id}><td><strong>{item.investigation_id}</strong><small>{item.title}</small></td><td>{item.research_question}</td><td><span className="source-state success">{item.status}</span></td><td>{item.created_at ? new Date(item.created_at).toLocaleString() : '—'}</td></tr>)}
            </tbody></table></div> : <EmptyState text="No investigations yet. Run research and save the retrieved sources to create your first record." onClick={() => setPage('research')} />}
          </section>}

          {page === 'evidence' && <section className="panel">
            <div className="section-heading"><div><p className="eyebrow">INTEGRITY REGISTRY</p><h2>Evidence records</h2><p className="muted">Source records and locally stored SHA-256 fingerprints.</p></div><Fingerprint size={22} /></div>
            {evidence.length ? <div className="evidence-list">{evidence.map(item => <article className="evidence-card" key={item.evidence_id}>
              <div className="evidence-head"><div><span className="eyebrow">EVIDENCE ID</span><h4>{item.evidence_id}</h4></div><span className={item.fingerprint ? 'source-state success' : 'source-state'}>{item.fingerprint ? 'FINGERPRINTED' : 'NOT FINGERPRINTED'}</span></div>
              <p>{item.claim}</p><a href={item.source_url} target="_blank" rel="noreferrer">{item.source_url} <ExternalLink size={13} /></a>
              <div className="fingerprint"><span>SHA-256</span><code>{item.fingerprint || 'Not generated'}</code></div>
              <div className="evidence-foot"><span>Investigation: {item.investigation_id}</span><span>Chain: {item.chain_status || 'not_submitted'}</span></div>
            </article>)}</div> : <EmptyState text="No evidence has been registered. Run research and save an investigation to create fingerprinted evidence records." onClick={() => setPage('research')} />}
            <p className="disclaimer"><AlertCircle size={14} /> A SHA-256 fingerprint detects changes when compared with a trusted stored value. It does not prove a claim is true or establish blockchain publication.</p>
          </section>}
          <footer>TAS · AUTONOMOUS AI INTELLIGENCE & ON-CHAIN VERIFICATION NETWORK</footer>
        </div>
      </main>
    </div>
  )
}

function TrackerRow({ number, title, detail, state }: { number: string; title: string; detail: string; state: string }) {
  const ready = /ready|operational|online|active/i.test(state)
  return <div className="tracker-row">
    <span className="tracker-number">{number}</span>
    <div className="tracker-copy"><strong>{title}</strong><small>{detail}</small></div>
    <span className={`tracker-status ${ready ? 'ready' : 'pending'}`}><i />{state.toUpperCase()}</span>
  </div>
}

function StackTile({ name, layer, status }: { name: string; layer: string; status: string }) {
  const active = status === 'ACTIVE'
  return <div className="stack-tile"><span>{layer}</span><strong>{name}</strong><small className={active ? 'stack-active' : 'stack-planned'}>{status}</small></div>
}

function Metric({ label, value, detail, good = false }: { label: string; value: string; detail: string; good?: boolean }) {
  return <div className="metric"><span>{label}</span><strong className={good ? 'good' : ''}>{value}</strong><small>{detail}</small></div>
}

function EmptyState({ text, onClick }: { text: string; onClick: () => void }) {
  return <div className="empty-state"><Database size={28} /><p>{text}</p><button className="secondary-button" onClick={onClick}><Plus size={15} /> Start research</button></div>
}

export default App
