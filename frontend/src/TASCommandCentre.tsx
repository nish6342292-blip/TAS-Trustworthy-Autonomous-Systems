import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Activity, BrainCircuit, Database, Fingerprint, FlaskConical, Network, Radio, Search, ShieldCheck, Wallet } from 'lucide-react'
import './TASCommandCentre.css'

const IntelligenceScene = lazy(() => import('./IntelligenceScene'))
type Health = { status?: string; ai_engine?: string; ai_analysis?: string; blockchain?: string; blockchain_enabled?: boolean; database?: string }
type Investigation = { investigation_id: string; title: string; research_question: string; status: string; created_at?: string }
type Evidence = { evidence_id: string; investigation_id: string; claim: string; source_url: string; reliability: string; fingerprint?: string | null; chain_status?: string; created_at?: string }
type AgentStatus = { status?: string; agents?: Record<string, string> }
type ChainStatus = { configured?: boolean; reachable?: boolean; chain_id?: string | null; writes_enabled?: boolean; message?: string }
type RegistryCheck = { evidence_id: string; exists_on_chain?: boolean; fingerprint_matches_on_chain?: boolean; network?: string; package_path?: string }
type EventLine = { at: string; label: string; detail: string }
type ResearchSource = { source_id: string; title: string; url: string; content?: string; snippet?: string; retrieval_status?: string; relevance_score?: number; relevance_reason?: string; source_type?: string; error?: string }
type ContradictionResult = { status?: string; comparison?: string; potential_signal?: string; shared_terms?: string[]; explanation?: string; verified_contradiction?: boolean; analysis_method?: string; limitations?: string[] }
const API = import.meta.env.VITE_API_BASE_URL || ''
async function get<T>(path: string): Promise<T> { const response = await fetch(API + path); const body = await response.json().catch(() => null); if (!response.ok) throw new Error((body && typeof body === 'object' && 'detail' in body ? String(body.detail) : 'API ' + response.status)); return body as T }
function asArray<T>(value: unknown): T[] { if (Array.isArray(value)) return value as T[]; if (value && typeof value === 'object' && 'value' in value && Array.isArray((value as { value?: unknown }).value)) return (value as { value: T[] }).value; if (value && typeof value === 'object' && 'items' in value && Array.isArray((value as { items?: unknown }).items)) return (value as { items: T[] }).items; return [] }
function useShaWorker() {
  const worker = useRef<Worker | null>(null)
  const pending = useRef(new Map<string, (value: string) => void>())
  useEffect(() => {
    const pendingResolvers = pending.current
    const instance = new Worker(new URL('./workers/sha256.worker.ts', import.meta.url), { type: 'module' })
    worker.current = instance
    instance.onmessage = (event: MessageEvent<{ id: string; hash?: string; error?: string }>) => {
      const resolve = pendingResolvers.get(event.data.id)
      if (resolve) {
        pendingResolvers.delete(event.data.id)
        resolve(event.data.hash || 'ERROR: ' + (event.data.error || 'hash failed'))
      }
    }
    instance.onerror = () => {
      if (worker.current === instance) worker.current = null
      instance.terminate()
      for (const resolve of pendingResolvers.values()) resolve('ERROR: worker failed')
      pendingResolvers.clear()
    }
    return () => {
      instance.terminate()
      if (worker.current === instance) worker.current = null
      for (const resolve of pendingResolvers.values()) resolve('ERROR: worker stopped')
      pendingResolvers.clear()
    }
  }, [])
  return useCallback((text: string) => new Promise<string>((resolve) => {
    const instance = worker.current
    if (!instance) {
      resolve('ERROR: worker unavailable')
      return
    }
    const id = crypto.randomUUID()
    pending.current.set(id, resolve)
    try {
      instance.postMessage({ id, text })
    } catch {
      pending.current.delete(id)
      resolve('ERROR: worker message failed')
    }
  }), [])
}
async function buildMerkle(leaves: string[], selectedIndex: number) {
  if (!leaves.length) return { root: '', proof: [] as string[] }
  const toBytes = (hex: string) => new Uint8Array((hex.match(/.{2}/g) || []).map(part => Number.parseInt(part, 16)))
  const digest = async (bytes: Uint8Array) => {
    const result = await crypto.subtle.digest('SHA-256', bytes.slice().buffer as ArrayBuffer)
    return Array.from(new Uint8Array(result), value => value.toString(16).padStart(2, '0')).join('')
  }
  let level = leaves.map(value => value.toLowerCase())
  let index = Math.max(0, Math.min(selectedIndex, level.length - 1))
  const proof: string[] = []
  while (level.length > 1) {
    const siblingIndex = index % 2 === 0 ? Math.min(index + 1, level.length - 1) : index - 1
    proof.push(level[siblingIndex])
    const next: string[] = []
    for (let i = 0; i < level.length; i += 2) {
      const right = level[i + 1] || level[i]
      const leftBytes = toBytes(level[i])
      const rightBytes = toBytes(right)
      const pair = new Uint8Array(leftBytes.length + rightBytes.length)
      pair.set(leftBytes)
      pair.set(rightBytes, leftBytes.length)
      next.push(await digest(pair))
    }
    index = Math.floor(index / 2)
    level = next
  }
  return { root: level[0], proof }
}
export default function TASCommandCentre() {
  const sha256 = useShaWorker()
  const [health, setHealth] = useState<Health | null>(null)
  const [agents, setAgents] = useState<AgentStatus | null>(null)
  const [chain, setChain] = useState<ChainStatus | null>(null)
  const [registryCheck, setRegistryCheck] = useState<RegistryCheck | null>(null)
  const [registryBusy, setRegistryBusy] = useState(false)
  const [registryError, setRegistryError] = useState('')
  const [chainEvidenceId, setChainEvidenceId] = useState('TAS-ONYX-TEST-20261214-001')
  const [chainFingerprint, setChainFingerprint] = useState('5a00c47ff06f82743439f9e94a2f4fcc9cdee8e57ee5924bd98e05a2a7306f78')
  const [investigations, setInvestigations] = useState<Investigation[]>([])
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [selected, setSelected] = useState('')
  const [question, setQuestion] = useState('')
  const [researchSources, setResearchSources] = useState<ResearchSource[]>([])
  const [selectedSourceIds, setSelectedSourceIds] = useState<string[]>([])
  const [preserveBusy, setPreserveBusy] = useState(false)
  const [preserveMessage, setPreserveMessage] = useState('')
  const [researchBusy, setResearchBusy] = useState(false)
  const [researchMessage, setResearchMessage] = useState('')
  const [researchError, setResearchError] = useState('')
  const [events, setEvents] = useState<EventLine[]>([])
  const [tamperText, setTamperText] = useState('TAS evidence integrity demonstration: original byte sequence.')
  const [expectedHash, setExpectedHash] = useState('')
  const [actualHash, setActualHash] = useState('')
  const [tamperBusy, setTamperBusy] = useState(false)
  const [soundOn, setSoundOn] = useState(false)
  const [merkle, setMerkle] = useState({ root: '', proof: [] as string[] })
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [filter, setFilter] = useState('')
  const [researchQualityNotice, setResearchQualityNotice] = useState('')
  const [claimA, setClaimA] = useState('')
  const [claimB, setClaimB] = useState('')
  const [contradictionBusy, setContradictionBusy] = useState(false)
  const [contradictionResult, setContradictionResult] = useState<ContradictionResult | null>(null)
  const [contradictionError, setContradictionError] = useState('')
  const online = health?.status === 'ok'
  const addEvent = useCallback((label: string, detail: string) => setEvents(current => [{ at: new Date().toLocaleTimeString(), label, detail }, ...current].slice(0, 24)), [])
  const refresh = useCallback(async () => {
    try {
      const [h, a, c, invResponse] = await Promise.all([get<Health>('/health'), get<AgentStatus>('/api/agents/status'), get<ChainStatus>('/api/chain/status'), get<unknown>('/api/investigations')])
      const inv = asArray<Investigation>(invResponse)
      setHealth(h); setAgents(a); setChain(c); setInvestigations(inv)
      const groups = await Promise.all(inv.map(item => get<unknown>('/api/investigations/' + encodeURIComponent(item.investigation_id) + '/evidence').then(value => asArray<Evidence>(value)).catch(() => [])))
      const all = groups.flat()
      setEvidence(all)
      if (!selected && all[0]) setSelected(all[0].evidence_id)
      addEvent('POLL', 'Backend snapshot refreshed · ' + all.length + ' evidence records')
    } catch { setHealth({ status: 'offline' }); addEvent('LINK', 'FastAPI unreachable · live data unavailable') }
  }, [addEvent, selected])
  useEffect(() => { const id = window.setTimeout(() => void refresh(), 0); const timer = window.setInterval(() => void refresh(), 10000); return () => { window.clearTimeout(id); window.clearInterval(timer) } }, [refresh])
  useEffect(() => { const onKey = (event: KeyboardEvent) => { if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); setPaletteOpen(value => !value) } if (event.key === 'Escape') setPaletteOpen(false) }; window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey) }, [])
  async function verifySelectedOnChain() {
    if (!chainEvidenceId.trim() || registryBusy) return
    setRegistryBusy(true); setRegistryError(''); setRegistryCheck(null)
    try {
      const exists = await get<RegistryCheck>('/api/chain/registry/evidence/' + encodeURIComponent(chainEvidenceId.trim()))
      if (!exists.exists_on_chain) { setRegistryCheck(exists); addEvent('CHAIN CHECK', chainEvidenceId.trim() + ' not found in configured Gno realm'); return }
      if (!/^[a-f0-9]{64}$/i.test(chainFingerprint.trim())) { setRegistryCheck(exists); setRegistryError('Evidence exists on-chain, but enter a valid 64-character SHA-256 fingerprint to compare.'); return }
      const response = await fetch(API + '/api/chain/registry/verify', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ evidence_id: chainEvidenceId.trim(), fingerprint: chainFingerprint.trim() }) })
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(body.detail || 'On-chain fingerprint verification failed')
      setRegistryCheck({ ...exists, ...body })
      addEvent('CHAIN VERIFY', body.fingerprint_matches_on_chain ? 'On-chain fingerprint matched for ' + chainEvidenceId.trim() : 'Fingerprint mismatch for ' + chainEvidenceId.trim())
    } catch (error) { setRegistryError(error instanceof Error ? error.message : 'On-chain registry query failed'); addEvent('CHAIN CHECK', 'Registry query unavailable · no verification claim made') }
    finally { setRegistryBusy(false) }
  }
  const selectedEvidence = evidence.find(item => item.evidence_id === selected) || null
  const leaves = useMemo(() => evidence.map(item => item.fingerprint).filter((value): value is string => !!value && /^[a-f0-9]{64}$/i.test(value)), [evidence])
  const selectedLeafIndex = Math.max(0, leaves.indexOf(selectedEvidence?.fingerprint || ''))
  useEffect(() => {
    let active = true
    void buildMerkle(leaves, selectedLeafIndex).then(result => { if (active) setMerkle(result) })
    return () => { active = false }
  }, [leaves, selectedLeafIndex])
  const agentsCount = Object.keys(agents?.agents || {}).length
  async function runResearch(event: React.FormEvent) {
    event.preventDefault(); if (question.trim().length < 5 || researchBusy) return
    setResearchBusy(true); setResearchError(''); setResearchMessage('')
    try {
      const response = await fetch(API + '/api/research', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: question.trim() }) })
      const body = await response.json()
      if (!response.ok) throw new Error(body.detail || 'Research request failed')
      const returnedSources: ResearchSource[] = Array.isArray(body.sources) ? body.sources : []
      const count = returnedSources.length || Number(body.source_count || 0)
      setResearchQualityNotice(body.quality_notice || 'Relevance and source labels are heuristic signals, not proof of credibility or truth.')
      const readable = returnedSources.filter(source => source.retrieval_status === 'success' && typeof source.content === 'string' && source.content.length >= 5 && /^https?:\/\//i.test(source.url || ''))
      setResearchSources(returnedSources)
      setSelectedSourceIds(readable.map(source => source.source_id))
      setPreserveMessage('')
      setResearchMessage(body.status === 'insufficient_query_specificity' ? 'Research not started: add a specific subject, entity, technology, location, date, or measurable question.' : 'Research completed. ' + count + ' source result(s); ' + readable.length + ' readable source(s) are eligible for preservation. Select sources below and save them to the evidence registry.')
      addEvent('RESEARCH', 'Research request completed · ' + count + ' source(s), ' + readable.length + ' readable')
      await refresh()
    } catch (error) { setResearchError(error instanceof Error ? error.message : 'Research failed') }
    finally { setResearchBusy(false) }
  }
  async function preserveSelectedSources() {
    const chosen = researchSources.filter(source => selectedSourceIds.includes(source.source_id) && source.retrieval_status === 'success' && typeof source.content === 'string' && source.content.length >= 5 && /^https?:\/\//i.test(source.url || ''))
    if (!chosen.length || preserveBusy) return
    setPreserveBusy(true); setPreserveMessage(''); setResearchError('')
    const investigationId = 'INV-' + crypto.randomUUID()
    let saved = 0; let fingerprinted = 0
    let stage = 'creating investigation'
    try {
      const createResponse = await fetch(API + '/api/investigations', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ investigation_id: investigationId, title: question.trim().slice(0, 490) || 'TAS research investigation', research_question: question.trim() }) })
      const createBody = await createResponse.json()
      if (!createResponse.ok) throw new Error(createBody.detail || 'Could not create investigation')
      for (const source of chosen) {
        stage = 'saving evidence from ' + (source.title || source.source_id)
        const sourceText = (source.content || '').slice(0, 10000)
        const claim = (source.title || source.snippet || 'Research source').slice(0, 3000)
        const evidenceResponse = await fetch(API + '/api/evidence', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ investigation_id: investigationId, claim, source_url: source.url, source_text: sourceText }) })
        const evidenceBody = await evidenceResponse.json()
        if (!evidenceResponse.ok) throw new Error(evidenceBody.detail || 'Evidence preservation failed')
        saved++
        stage = 'fingerprinting evidence ' + evidenceBody.evidence_id
        const fingerprintPayload = { evidence_id: evidenceBody.evidence_id, investigation_id: evidenceBody.investigation_id, claim: evidenceBody.claim, source_url: evidenceBody.source_url, source_text: evidenceBody.source_text }
        const verifyResponse = await fetch(API + '/api/verification', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ evidence: fingerprintPayload }) })
        const verifyBody = await verifyResponse.json()
        if (!verifyResponse.ok) throw new Error(verifyBody.detail || 'Fingerprint storage failed')
        fingerprinted++
      }
      setPreserveMessage('Saved investigation ' + investigationId + '. Preserved ' + saved + ' source(s); stored ' + fingerprinted + ' SHA-256 fingerprint(s).')
      addEvent('PRESERVE', saved + ' source(s) saved to SQLite; ' + fingerprinted + ' fingerprint(s) stored')
      await refresh()
    } catch (error) {
      setPreserveMessage('Preservation stopped while ' + stage + '. Saved ' + saved + ' evidence record(s) and stored ' + fingerprinted + ' fingerprint(s). ' + (error instanceof Error ? error.message : 'Unknown error'))
      addEvent('PRESERVE', 'Preservation stopped after ' + saved + ' saved record(s)')
      await refresh()
    } finally { setPreserveBusy(false) }
  }
  async function runContradiction(event: React.FormEvent) {
    event.preventDefault()
    if (claimA.trim().length < 3 || claimB.trim().length < 3 || contradictionBusy) return
    setContradictionBusy(true); setContradictionError(''); setContradictionResult(null)
    try {
      const response = await fetch(API + '/api/contradictions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ claim_a: claimA.trim(), claim_b: claimB.trim() })
      })
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(body.detail || 'Contradiction analysis failed')
      setContradictionResult(body)
      addEvent('CONTRADICTION', 'Claim comparison completed · ' + (body.potential_signal || body.comparison || 'review required'))
    } catch (error) {
      setContradictionError(error instanceof Error ? error.message : 'Contradiction analysis failed')
    } finally {
      setContradictionBusy(false)
    }
  }
  async function runTamper() {
    setTamperBusy(true)
    try {
      const original = await sha256(tamperText)
      const mutated = tamperText.length ? tamperText.slice(0, -1) + String.fromCharCode(tamperText.charCodeAt(tamperText.length - 1) ^ 1) : 'x'
      const changed = await sha256(mutated)
      setExpectedHash(original); setActualHash(changed)
      addEvent('INTEGRITY', original === changed ? 'Digest unchanged' : 'Browser-local tamper test detected a changed byte')
    } finally { setTamperBusy(false) }
  }
  const filtered = investigations.filter(item => (item.title + ' ' + item.investigation_id).toLowerCase().includes(filter.toLowerCase()))
  return <div className="tas-shell">
    <aside className="tas-side"><div className="tas-brand"><span className="tas-brand-mark"><Network size={19}/></span><span>TAS<span style={{color:'var(--cyan)'}}> / </span>NETWORK</span></div><div className="tas-nav-label">INTELLIGENCE SYSTEMS</div><nav className="tas-nav" aria-label="Primary navigation"><button className="active"><Activity size={15}/> Command centre</button><button onClick={() => document.getElementById('research')?.scrollIntoView({behavior:'smooth'})}><Search size={15}/> Research console</button><button onClick={() => document.getElementById('evidence')?.scrollIntoView({behavior:'smooth'})}><Database size={15}/> Evidence registry</button><button onClick={() => document.getElementById('integrity')?.scrollIntoView({behavior:'smooth'})}><Fingerprint size={15}/> Integrity lab</button><button onClick={() => document.getElementById('chain')?.scrollIntoView({behavior:'smooth'})}><ShieldCheck size={15}/> Chain status</button></nav><div className="tas-side-foot">TAS INTELLIGENCE NETWORK<br/>BUILD · REAL API MODE<br/>POLL INTERVAL · 10 SEC</div></aside>
    <main className="tas-main"><header className="tas-top"><span className="tas-kicker">AUTONOMOUS INTELLIGENCE / EVIDENCE INTEGRITY</span><span className="tas-status"><i className={'tas-dot ' + (online ? 'online' : '')}/>{online ? 'FASTAPI LINK · ONLINE' : 'FASTAPI LINK · OFFLINE'}</span></header>
    <div className="tas-content"><section className="tas-head"><div><div className="tas-kicker">FIELD OPERATIONS / OVERVIEW</div><h1>Trust, verified.</h1><p>From information to verifiable evidence. Every state is grounded in the connected TAS API.</p></div><button className="tas-button" onClick={() => document.getElementById('research')?.scrollIntoView({behavior:'smooth'})}>＋ Start an investigation</button></section>
    <section className="tas-grid" aria-label="Live platform metrics"><article className="tas-card"><div className="tas-stat-label">Investigations</div><div className="tas-stat-value">{investigations.length}</div><div className="tas-stat-note">Records returned by FastAPI</div></article><article className="tas-card"><div className="tas-stat-label">Evidence records</div><div className="tas-stat-value">{evidence.length}</div><div className="tas-stat-note">Stored evidence entries</div></article><article className="tas-card"><div className="tas-stat-label">SHA-256 fingerprints</div><div className="tas-stat-value">{leaves.length}</div><div className="tas-stat-note">Valid 64-character digests</div></article><article className="tas-card"><div className="tas-stat-label">Agents reported</div><div className="tas-stat-value">{agentsCount}</div><div className="tas-stat-note">{agents?.status || 'Awaiting agent status'}</div></article></section>
    <section className="tas-layout"><article className="tas-card tas-scene-card"><div className="tas-scene-head"><strong>INTELLIGENCE CORE</strong><span>LIVE SPATIAL TELEMETRY · SCHEMATIC NETWORK</span></div><div className="tas-scene">{/* R3F scene uses a graceful static fallback */}<Suspense fallback={<div className="tas-scene-fallback">Initializing 3D intelligence core…</div>}><IntelligenceScene/></Suspense></div><div className="tas-scene-foot"><span>COLLECT → ANALYSE → PRESERVE → FINGERPRINT → VERIFY</span><span>WEBGL / FALLBACK ENABLED</span></div></article>
    <article className="tas-card"><div className="tas-panel-title"><h2>Operational pipeline</h2><span className="tas-chip">API-OBSERVED</span></div><div className="tas-pipeline">{[['01','COLLECT','Research sources'],['02','ANALYSE','Agent orchestration'],['03','PRESERVE','Local evidence registry'],['04','FINGERPRINT','SHA-256 integrity'],['05','VERIFY','Comparison and chain review']].map(([n,title,desc])=><div className="tas-stage" key={n}><i/><div><b>{n} / {title}</b><small>{desc}</small></div></div>)}</div><div style={{marginTop:17}} className="tas-muted">The pipeline is a workflow map. Individual stage completion is shown only when the corresponding API operation returns a result.</div></article></section>
    <section className="tas-lower"><article className="tas-card" id="research"><div className="tas-panel-title"><h2><FlaskConical size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--cyan)'}}/>Research console</h2><span className="tas-chip">FASTAPI</span></div><form className="tas-form" onSubmit={runResearch}><textarea aria-label="Research question" value={question} onChange={event=>setQuestion(event.target.value)} placeholder="Enter a focused research question…"/><button className="tas-button" disabled={researchBusy || question.trim().length<5}>{researchBusy?'Research running…':'Run research →'}</button></form>{researchMessage&&<p className="tas-muted" role="status">{researchMessage}</p>}{researchQualityNotice&&<p className="tas-muted">QUALITY NOTE · {researchQualityNotice}</p>}{researchError&&<p className="tas-alert" role="alert">{researchError}</p>}{researchSources.length>0&&<div style={{marginTop:14}}><div className="tas-panel-title"><h2>Retrieved sources · select to preserve</h2><span className="tas-chip">{researchSources.filter(source=>source.retrieval_status==='success').length} READABLE</span></div><div style={{display:'grid',gap:9,marginTop:10}}>{researchSources.map(source=><label key={source.source_id} style={{display:'flex',gap:10,alignItems:'flex-start',padding:10,border:'1px solid var(--line)',borderRadius:6,opacity:source.retrieval_status==='success'?1:.55}}><input type="checkbox" checked={selectedSourceIds.includes(source.source_id)} disabled={source.retrieval_status!=='success'||preserveBusy} onChange={event=>setSelectedSourceIds(current=>event.target.checked?[...current,source.source_id]:current.filter(id=>id!==source.source_id))}/><span style={{minWidth:0}}><b>{source.title || source.source_id}</b><small style={{display:'block',overflowWrap:'anywhere',color:'var(--cyan)'}}>{source.url}</small><small style={{display:'block',color:'var(--muted)'}}>{source.retrieval_status==='success'?'Readable · '+(source.content?.length||0)+' chars · relevance '+Number(source.relevance_score||0).toFixed(2)+' · '+(source.source_type||'unknown source type'):(source.error || source.retrieval_status || 'Not retrievable')}</small><small style={{display:'block',color:'var(--muted)'}}>{source.relevance_reason || ''}</small></span></label>)}</div><button className="tas-button" style={{marginTop:12}} onClick={()=>void preserveSelectedSources()} disabled={preserveBusy||selectedSourceIds.length===0}>{preserveBusy?'Preserving and fingerprinting…':'Preserve selected sources · '+selectedSourceIds.length}</button>{preserveMessage&&<p className="tas-muted" role="status">{preserveMessage}</p>}</div>}</article>
    <article className="tas-card" id="chain"><div className="tas-panel-title"><h2><Wallet size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--amber)'}}/>Gno network status</h2><span className="tas-chip">READ-ONLY</span></div><div className="tas-list"><div className="tas-row"><span>RPC configured</span><b>{chain?.configured?'YES':'NO'}</b></div><div className="tas-row"><span>Node reachable</span><b>{chain?.reachable?'YES':'NO'}</b></div><div className="tas-row"><span>Chain ID</span><b>{chain?.chain_id || 'NOT REPORTED'}</b></div><div className="tas-row"><span>Writes enabled</span><b style={{color:chain?.writes_enabled?'var(--green)':'var(--amber)'}}>{chain?.writes_enabled?'YES':'DISABLED'}</b></div></div><p className="tas-muted">{chain?.message || 'Waiting for chain status API.'} A healthy RPC response does not prove a TAS realm deployment.</p>
    <div style={{borderTop:'1px solid var(--line)',marginTop:12,paddingTop:12}}>
      <div className="tas-panel-title"><h2>On-chain evidence verification</h2><span className="tas-chip">ONYX · READ ONLY</span></div>
      <p className="tas-muted">Queries the deployed Gno realm directly. No wallet signing or transaction submission occurs. The fields are prefilled with your confirmed Onyx test registration; replace them to check another record.</p>
      <div className="tas-form">
        <input aria-label="On-chain evidence ID" value={chainEvidenceId} onChange={event=>setChainEvidenceId(event.target.value)} placeholder="Evidence ID"/>
        <input aria-label="Expected SHA-256 fingerprint" value={chainFingerprint} onChange={event=>setChainFingerprint(event.target.value)} placeholder="64-character SHA-256 fingerprint"/>
      </div>
      <button className="tas-button secondary" style={{marginTop:10}} onClick={()=>void verifySelectedOnChain()} disabled={!chainEvidenceId.trim() || registryBusy}>{registryBusy?'Querying Gno registry…':'Verify evidence on-chain →'}</button>
      {registryCheck&&<div style={{marginTop:12}}>
        <div className="tas-row"><span>Evidence ID exists</span><b style={{color:registryCheck.exists_on_chain?'var(--green)':'var(--rose)'}}>{registryCheck.exists_on_chain?'YES':'NO'}</b></div>
        {registryCheck.fingerprint_matches_on_chain!==undefined&&<div className="tas-row"><span>SHA-256 matches realm</span><b style={{color:registryCheck.fingerprint_matches_on_chain?'var(--green)':'var(--rose)'}}>{registryCheck.fingerprint_matches_on_chain?'MATCH':'MISMATCH'}</b></div>}
        <div className="tas-row"><span>Network</span><b>{registryCheck.network || 'UNKNOWN'}</b></div>
        <div className="tas-row"><span>Realm</span><b style={{maxWidth:'65%',overflowWrap:'anywhere'}}>{registryCheck.package_path || 'NOT REPORTED'}</b></div>
        <p className="tas-muted">{registryCheck.fingerprint_matches_on_chain===true?'ON-CHAIN VERIFIED · stored fingerprint matches.':registryCheck.exists_on_chain?'RECORD FOUND · fingerprint not verified.':'NOT FOUND · this record is not in the configured realm.'}</p>
      </div>}
      {registryError&&<p className="tas-alert" role="alert">{registryError}</p>}
    </div></article>
    <article className="tas-card" id="evidence"><div className="tas-panel-title"><h2><Database size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--green)'}}/>Evidence registry</h2><span className="tas-chip">{evidence.length} RECORDS</span></div>{evidence.length===0?<p className="tas-muted">No evidence records are currently returned by the API. Run research and preserve source records to populate this registry.</p>:<><div className="tas-form"><select aria-label="Select evidence record" value={selected} onChange={event=>setSelected(event.target.value)} style={{background:'#060b13',color:'var(--ink)',border:'1px solid #253246',padding:10,borderRadius:6}}>{evidence.map(item=><option key={item.evidence_id} value={item.evidence_id}>{item.evidence_id} · {item.claim.slice(0,55)}</option>)}</select></div>{selectedEvidence&&<><p className="tas-muted">{selectedEvidence.claim}</p><div className="tas-hash">{selectedEvidence.fingerprint || 'No stored fingerprint for this record.'}</div><p className="tas-muted">Chain status: {selectedEvidence.chain_status || 'Not reported'}</p></>}</>}</article>
    <article className="tas-card" id="integrity"><div className="tas-panel-title"><h2><Fingerprint size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--rose)'}}/>Tamper & Merkle lab</h2><span className="tas-chip">BROWSER SHA-256</span></div><p className="tas-muted">This isolated sandbox hashes the exact text below using Web Crypto in a Web Worker. It demonstrates byte-level change detection; it does not alter a stored evidence record.</p><textarea aria-label="Tamper demonstration text" value={tamperText} onChange={event=>setTamperText(event.target.value)} style={{width:'100%',minHeight:70,background:'#060b13',border:'1px solid #253246',color:'var(--ink)',padding:10,borderRadius:6}}/><button className="tas-button secondary" style={{marginTop:9}} onClick={()=>void runTamper()} disabled={tamperBusy}>{tamperBusy?'Hashing in worker…':'Mutate one byte & re-hash'}</button>{expectedHash&&<div style={{marginTop:12}}><div className="tas-stat-label">Original SHA-256</div><div className="tas-hash">{expectedHash}</div><div className="tas-stat-label" style={{marginTop:8}}>Mutated SHA-256</div><div className="tas-hash" style={{color:'var(--rose)'}}>{actualHash}</div><p className="tas-muted">{expectedHash===actualHash?'Digest matches':'Changed byte detected · digest mismatch'}</p></div>}<div style={{borderTop:'1px solid var(--line)',marginTop:13,paddingTop:12}}><div className="tas-stat-label">Merkle root · computed from stored fingerprints</div><div className="tas-hash">{merkle.root || 'Awaiting valid evidence fingerprints'}</div><div className="tas-proof">{merkle.proof.slice(0,4).map((hash,index)=><code key={index}>SIBLING {index+1}: {hash.slice(0,12)}…</code>)}</div><p className="tas-muted">Proof is recomputed with SHA-256 over the returned fingerprints in a local binary Merkle tree; no on-chain root is asserted.</p></div></article></section>
    <section className="tas-lower"><article className="tas-card"><div className="tas-panel-title"><h2><BrainCircuit size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--cyan)'}}/>Agent telemetry</h2><span className="tas-chip">10S POLL</span></div>{Object.entries(agents?.agents||{}).length?Object.entries(agents?.agents||{}).map(([name,state])=><div className="tas-row" key={name}><span>{name}</span><b style={{color:state==='ready'?'var(--green)':'var(--amber)'}}>{state}</b></div>):<p className="tas-muted">Agent status unavailable.</p>}</article><article className="tas-card"><div className="tas-panel-title"><h2><Radio size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--cyan)'}}/>Live operations feed</h2><span className="tas-chip">POLL EVENTS</span></div><div className="tas-feed" aria-live="polite">{events.map((event,index)=><div className="tas-event" key={index}><time>{event.at}</time><span><b>{event.label}</b> · {event.detail}</span></div>)}</div><p className="tas-muted">This branch uses 10-second API polling. The backend currently exposes no SSE/WebSocket event stream.</p></article></section>
    <section className="tas-lower"><article className="tas-card" id="contradictions" style={{gridColumn:'1 / -1'}}><div className="tas-panel-title"><h2><BrainCircuit size={15} style={{verticalAlign:'middle',marginRight:8,color:'var(--cyan)'}}/>Contradiction analysis</h2><span className="tas-chip">LIVE API OPERATION</span></div><p className="tas-muted">Compare two claims using a deterministic lexical screen. Signals are prompts for human review, never proof of a factual contradiction.</p><form className="tas-form" onSubmit={runContradiction}><textarea aria-label="First claim" value={claimA} onChange={event=>setClaimA(event.target.value)} placeholder="Claim A…" required minLength={3}/><textarea aria-label="Second claim" value={claimB} onChange={event=>setClaimB(event.target.value)} placeholder="Claim B…" required minLength={3}/><button className="tas-button" disabled={contradictionBusy || claimA.trim().length<3 || claimB.trim().length<3}>{contradictionBusy?'Comparing claims…':'Compare claims →'}</button></form>{contradictionError&&<p className="tas-alert" role="alert">{contradictionError}</p>}{contradictionResult&&<div style={{marginTop:14,borderTop:'1px solid var(--line)',paddingTop:12}}><div className="tas-row"><span>Review status</span><b>{contradictionResult.comparison || 'requires_review'}</b></div><div className="tas-row"><span>Detected signal</span><b>{contradictionResult.potential_signal || 'not reported'}</b></div><div className="tas-row"><span>Shared terms</span><b>{(contradictionResult.shared_terms || []).join(', ') || 'none'}</b></div><p className="tas-muted">{contradictionResult.explanation}</p><p className="tas-muted">Verified contradiction: NO · Method: {contradictionResult.analysis_method || 'not reported'}</p>{(contradictionResult.limitations || []).map((item,index)=><small key={index} style={{display:'block',color:'var(--muted)',marginTop:4}}>• {item}</small>)}</div>}</article></section>
    <footer className="tas-footer">TAS INTELLIGENCE NETWORK · INTEGRITY IS COMPUTED, NOT ASSUMED</footer></div></main>
    {paletteOpen&&<div role="dialog" aria-modal="true" aria-label="Command palette" onClick={()=>setPaletteOpen(false)} style={{position:'fixed',inset:0,zIndex:30,background:'#02040bd9',display:'grid',placeItems:'start center',paddingTop:'18vh'}}><div className="tas-card" onClick={event=>event.stopPropagation()} style={{width:'min(560px,92vw)'}}><div className="tas-panel-title"><h2>Command palette</h2><span className="tas-chip">ESC TO CLOSE</span></div><input autoFocus value={filter} onChange={event=>setFilter(event.target.value)} placeholder="Search investigations…" style={{width:'100%',padding:12,background:'#050a12',border:'1px solid var(--line)',color:'var(--ink)',borderRadius:6}}/><div style={{marginTop:12,maxHeight:260,overflow:'auto'}}>{filtered.map(item=><button key={item.investigation_id} onClick={()=>{setPaletteOpen(false);document.getElementById('evidence')?.scrollIntoView({behavior:'smooth'})}} style={{width:'100%',display:'block',textAlign:'left',padding:11,background:'transparent',border:0,borderBottom:'1px solid var(--line)',color:'var(--ink)'}}><b>{item.title}</b><div className="tas-muted">{item.investigation_id}</div></button>)}</div></div></div>}
    <button aria-label={soundOn?'Mute interface sounds':'Enable interface sounds'} onClick={()=>{const next=!soundOn;setSoundOn(next);if(next){const AudioContextClass=window.AudioContext;if(AudioContextClass){const context=new AudioContextClass();const oscillator=context.createOscillator();const gain=context.createGain();oscillator.type='sine';oscillator.frequency.value=660;gain.gain.setValueAtTime(0.025,context.currentTime);gain.gain.exponentialRampToValueAtTime(0.0001,context.currentTime+0.12);oscillator.connect(gain);gain.connect(context.destination);oscillator.start();oscillator.stop(context.currentTime+0.12);oscillator.onended=()=>void context.close()}}}} title="Toggle subtle interface sound" style={{position:'fixed',right:16,bottom:16,zIndex:10,background:'#0c1420',color:'#9fb0c5',border:'1px solid var(--line)',borderRadius:30,padding:'9px 12px',fontSize:10}}>{soundOn?'SOUND ON':'SOUND OFF'}</button>
  </div>
}
