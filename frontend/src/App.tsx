import { useEffect, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, Stars } from '@react-three/drei'
import { ShieldCheck, Activity, Search, Network, Database, RefreshCw } from 'lucide-react'
import './App.css'

function Core() {
  return (
    <>
      <ambientLight intensity={1} />
      <pointLight position={[3, 3, 3]} color="#35e8c4" intensity={3} />
      <Stars count={700} />
      <mesh>
        <icosahedronGeometry args={[1.2, 2]} />
        <meshStandardMaterial color="#12bda4" wireframe emissive="#087c70" />
      </mesh>
      <OrbitControls enableZoom={false} autoRotate />
    </>
  )
}

function App() {
  const [status, setStatus] = useState('Checking...')
  const [investigations, setInvestigations] = useState(0)
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState('')
  const [busy, setBusy] = useState(false)

  async function refresh() {
    try {
      const response = await fetch('/health')
      setStatus(response.ok ? 'ONLINE' : 'OFFLINE')
      const data = await fetch('/api/investigations')
      if (data.ok) {
        const json = await data.json()
        setInvestigations(Array.isArray(json) ? json.length : (json.investigations?.length ?? 0))
      }
    } catch {
      setStatus('OFFLINE')
    }
  }

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), 15000)
    return () => window.clearInterval(timer)
  }, [])

  async function research(e: React.FormEvent) {
    e.preventDefault()
    if (!question.trim()) return
    setBusy(true)
    setResult('')
    try {
      const response = await fetch('/api/research', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })
      const data = await response.json()
      setResult(JSON.stringify(data, null, 2))
    } catch {
      setResult('Backend unavailable. Start FastAPI on port 8000.')
    }
    setBusy(false)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><ShieldCheck size={28} /> <span>TAS<span className="accent">.</span></span></div>
        <p className="side-label">INTELLIGENCE NETWORK</p>
        <div className="side-link active"><Activity /> Overview</div>
        <div className="side-link"><Search /> Research</div>
        <div className="side-link"><Network /> Investigations</div>
        <div className="side-link"><Database /> Evidence registry</div>
        <div className="side-status">? LOCAL DEVELOPMENT</div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <span>COMMAND CENTRE / OVERVIEW</span>
          <button className="refresh" onClick={refresh}><RefreshCw size={16} /> Refresh</button>
        </header>

        <section className="intro">
          <p className="eyebrow">AUTONOMOUS INTELLIGENCE PLATFORM</p>
          <h1>Trust, verified<span className="accent">.</span></h1>
          <p>Research intelligence. Evidence integrity. On-chain verification.</p>
        </section>

        <section className="hero">
          <div className="hero-text">
            <p className="eyebrow">TAS INTELLIGENCE CORE</p>
            <h2>From information<br />to <span className="accent">verifiable truth.</span></h2>
            <p>Coordinate intelligent agents, investigate claims and build verifiable evidence records.</p>
            <div className="hero-tag">? NETWORK VISUALIZATION ACTIVE</div>
          </div>
          <div className="scene"><Canvas camera={{ position: [0, 0, 5] }}><Core /></Canvas></div>
        </section>

        <section className="metrics">
          <div className="metric"><span>BACKEND STATUS</span><strong className={status === 'ONLINE' ? 'good' : ''}>{status}</strong><small>FastAPI connectivity</small></div>
          <div className="metric"><span>INVESTIGATIONS</span><strong>{investigations}</strong><small>Registered records</small></div>
          <div className="metric"><span>VERIFICATION</span><strong>READY</strong><small>Evidence API</small></div>
        </section>

        <section className="workspace">
          <div className="section-heading"><div><p className="eyebrow">AGENT WORKFLOW</p><h2>Research console</h2></div><Search /></div>
          <form onSubmit={research}>
            <label>RESEARCH QUESTION</label>
            <textarea value={question} onChange={e => setQuestion(e.target.value)} placeholder="Enter a claim or question for TAS to investigate..." />
            <button className="submit" disabled={busy}>{busy ? 'Processing...' : 'Run research ?'}</button>
          </form>
          {result && <pre className="result">{result}</pre>}
        </section>

        <footer>TAS · AUTONOMOUS AI INTELLIGENCE & ON-CHAIN VERIFICATION NETWORK</footer>
      </main>
    </div>
  )
}

export default App

