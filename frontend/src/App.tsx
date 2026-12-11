import { Routes, Route, NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Search, Shield, Network, Database,
  FileCheck, Link2, Users, Activity,
} from 'lucide-react'
import CommandCenter from './pages/CommandCenter'
import NewInvestigation from './pages/NewInvestigation'
import InvestigationDetail from './pages/InvestigationDetail'
import ContradictionGraph from './pages/ContradictionGraph'
import EvidenceVault from './pages/EvidenceVault'
import VerificationCenter from './pages/VerificationCenter'
import OnChainExplorer from './pages/OnChainExplorer'

const nav = [
  { to: '/', label: 'Command Center', icon: LayoutDashboard },
  { to: '/new', label: 'New Investigation', icon: Search },
  { to: '/verification', label: 'Verification', icon: Shield },
  { to: '/chain', label: 'On-chain Explorer', icon: Link2 },
]

export default function App() {
  return (
    <div className="min-h-screen flex">
      <aside className="w-60 shrink-0 bg-navy-800 border-r border-slate-800 flex flex-col">
        <div className="p-5 border-b border-slate-800">
          <div className="flex items-center gap-2">
            <Activity className="w-6 h-6 text-accent-cyan" />
            <div>
              <div className="font-semibold tracking-wide text-white">TAS</div>
              <div className="text-[10px] text-slate-500 uppercase tracking-widest">Intelligence Protocol</div>
            </div>
          </div>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive
                    ? 'bg-accent-cyan/10 text-accent-cyan'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-navy-700'
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t border-slate-800 text-[11px] text-slate-600">
          Investigate · Corroborate · Verify · Preserve
        </div>
      </aside>
      <main className="flex-1 overflow-auto">
        <Routes>
          <Route path="/" element={<CommandCenter />} />
          <Route path="/new" element={<NewInvestigation />} />
          <Route path="/investigations/:id" element={<InvestigationDetail />} />
          <Route path="/investigations/:id/graph" element={<ContradictionGraph />} />
          <Route path="/investigations/:id/evidence" element={<EvidenceVault />} />
          <Route path="/verification" element={<VerificationCenter />} />
          <Route path="/chain" element={<OnChainExplorer />} />
        </Routes>
      </main>
    </div>
  )
}
