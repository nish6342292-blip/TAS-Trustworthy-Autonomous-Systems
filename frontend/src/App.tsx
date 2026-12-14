import { useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { Float, OrbitControls, Sparkles, Stars } from '@react-three/drei'
import type { Group } from 'three'
import {
  Activity, AlertCircle, CheckCircle2, Database, ExternalLink, FileCheck2,
  Fingerprint, LoaderCircle, Network, RefreshCw, Search, ShieldCheck,
  Sparkles, Plus, ArrowUpRight
} from 'lucide-react'
import './App.css'

type Page = 'overview' | 'research' | 'investigations' | 'evidence'
type Source = {
  title?: string
  url: string
  snippet?: string
  content?: string
  retrieval_status?: string
  error?: string | null
  provider?: string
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

function Core() {
  const coreRef = useRef<Group>(null)
  const orbitRef = useRef<Group>(null)

  useFrame((state, delta) => {
    if (coreRef.current) {
      coreRef.current.rotation.y += delta * 0.13
      coreRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.18) * 0.08
    }
    if (orbitRef.current) orbitRef.current.rotation.z -= delta * 0.075
  })

  return <>
    <color attach="background" args={['#07141b']} />
    <fog attach="fog" args={['#07141b', 5, 11]} />
    <ambientLight intensity={0.75} />
    <pointLight position={[3, 2, 3]} color="#4cebd0" intensity={24} distance={8} />
    <pointLight position={[-3, -2, -2]} color="#2879a8" intensity={13} distance={7} />
    <Stars radius={75} depth={35} count={1100} factor={2.2} saturation={0} fade speed={0.35} />
    <Sparkles count={90} scale={4.2} size={2.1} speed={0.3} opacity={0.62} color="#5cebd0" />
    <group ref={coreRef}>
      <mesh>
        <icosahedronGeometry args={[1.08, 2]} />
        <meshStandardMaterial color="#1b8f86" emissive="#087b70" emissiveIntensity={0.75} wireframe roughness={0.28} metalness={0.7} />
      </mesh>
      <mesh>
        <icosahedronGeometry args={[0.72, 1]} />
        <meshPhysicalMaterial color="#9af8e4" emissive="#1bbba6" emissiveIntensity={0.55} transparent opacity={0.12} roughness={0.12} metalness={0.35} wireframe />
      </mesh>
      <mesh>
        <sphereGeometry args={[0.18, 32, 32]} />
        <meshBasicMaterial color="#b8fff1" />
      </mesh>
    </group>
    <group ref={orbitRef}>
      <mesh rotation={[Math.PI / 2.45, 0.25, 0]}>
        <torusGeometry args={[1.62, 0.009, 8, 180]} />
        <meshBasicMaterial color="#47ddc2" transparent opacity={0.72} />
      </mesh>
      <mesh rotation={[0.9, Math.PI / 2.7, 0.45]}>
        <torusGeometry args={[1.9, 0.006, 8, 180]} />
        <meshBasicMaterial color="#4d8fb1" transparent opacity={0.55} />
      </mesh>
      <Float speed={1.4} rotationIntensity={0.2} floatIntensity={0.25}>
        <mesh position={[1.58, 0.3, 0.18]}>
          <octahedronGeometry args={[0.075, 0]} />
          <meshBasicMaterial color="#b1fff0" />
        </mesh>
      </Float>
      <Float speed={1.1} rotationIntensity={0.3} floatIntensity={0.2}>
        <mesh position={[-1.15, -0.95, 0.3]}>
          <sphereGeometry args={[0.055, 20, 20]} />
          <meshBasicMaterial color="#5c9fd1" />
        </mesh>
      </Float>
    </group>
    <OrbitControls enablePan={false} enableZoom={false} autoRotate autoRotateSpeed={0.22} minPolarAngle={Math.PI / 2.8} maxPolarAngle={Math.PI / 1.8} />
  </>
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
  const [investigations, setInvestigations] = useState<Investigation[]>([])
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [question, setQuestion] = useState('')
  const [research, setResearch] = useState<ResearchResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  const refresh = useCallback(async () => {
    try {
      const [health, items] = await Promise.all([
        api<{ status: string }>('/health'),
        api<Investigation[]>('/api/investigations'),
      ])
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
    void refresh()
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
          <button className="refresh" onClick={() => void refresh()}><RefreshCw size={15} /> Refresh data</button>
        </header>
        <div className="content">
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
              <div className="scene"><div className="scene-grid" /><div className="scene-orbit-label scene-label-top"><span className="scene-pulse" /> INTELLIGENCE CORE <b>01</b></div><Canvas dpr={[1, 1.7]} gl={{ antialias: true, alpha: false }} camera={{ position: [0, 0, 5.2], fov: 42 }}><Core /></Canvas><div className="scene-orbit-label scene-label-bottom"><span>ENCRYPTED SIGNAL</span><i /> <span>LIVE VISUALIZATION</span></div></div>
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
                {source.error && <small className="error-text">{source.error}</small>}
              </article>)}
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

function Metric({ label, value, detail, good = false }: { label: string; value: string; detail: string; good?: boolean }) {
  return <div className="metric"><span>{label}</span><strong className={good ? 'good' : ''}>{value}</strong><small>{detail}</small></div>
}

function EmptyState({ text, onClick }: { text: string; onClick: () => void }) {
  return <div className="empty-state"><Database size={28} /><p>{text}</p><button className="secondary-button" onClick={onClick}><Plus size={15} /> Start research</button></div>
}

export default App
