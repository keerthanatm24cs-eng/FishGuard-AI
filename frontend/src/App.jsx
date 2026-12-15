import { Routes, Route, Link, Outlet, useNavigate } from 'react-router-dom'
import { Fish, ShieldCheck } from 'lucide-react'
import { useAuth, Guard } from './auth'
import Landing from './pages/Landing'; import { Login, Register } from './pages/Auth'; import Learn from './pages/Learn'
import Trace from './pages/Trace'; import Scan from './pages/Scan'; import Identify from './pages/Identify'
import ReportReview from './pages/admin/ReportReview'
import Customer from './pages/Customer'; import Supplier from './pages/Supplier'; import Admin from './pages/Admin'
function Layout() {
  const { role, logout } = useAuth(); const nav = useNavigate()
  const L = ({ to, children }) => <Link to={to} className="text-sm text-slate-200 hover:text-white">{children}</Link>
  return <div className="flex min-h-screen flex-col bg-slate-50 font-sans text-slate-800">
    <header className="bg-gradient-to-r from-slate-950 to-cyan-950"><nav className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
      <Link to="/" className="mr-auto flex items-center gap-2 font-display text-lg font-bold text-white"><Fish className="text-teal-300" />FishGuard AI</Link>
      {role && <L to={`/${role}`}>Dashboard</L>}<L to="/scan">Scan QR</L><L to="/identify">Identify fish</L><L to="/learn">Safety info</L>
      {role ? <button onClick={() => { logout(); nav('/') }} className="rounded-lg border border-white/30 px-3 py-1 text-sm text-white hover:bg-white/10">Log out</button>
        : <><L to="/login">Log in</L><Link to="/register" className="rounded-lg bg-teal-500 px-3 py-1 text-sm font-semibold text-white hover:bg-teal-400">Get started</Link></>}
    </nav></header>
    <main className="flex-1"><Outlet /></main>
    <footer className="bg-slate-950 px-4 py-8 text-sm text-slate-400"><div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-4"><span className="flex items-center gap-2"><ShieldCheck size={16} />FishGuard AI · seafood traceability and laboratory verification</span><span>Contact: hello@fishguard.example (placeholder) · Educational information, not medical advice.</span></div></footer></div>
}
export default () => <Routes><Route element={<Layout />}>
  <Route index element={<Landing />} /><Route path="login" element={<Login />} /><Route path="register" element={<Register />} />
  <Route path="learn" element={<Learn />} /><Route path="scan" element={<Scan />} /><Route path="identify" element={<Identify />} /><Route path="trace/:token" element={<Trace />} />
  <Route path="customer" element={<Guard role="customer"><Customer /></Guard>} /><Route path="supplier" element={<Guard role="supplier"><Supplier /></Guard>} /><Route path="admin/reports/:id" element={<Guard role="admin"><ReportReview /></Guard>} /><Route path="admin" element={<Guard role="admin"><Admin /></Guard>} />
  <Route path="*" element={<div className="p-16 text-center">Page not found. <Link className="text-teal-700 underline" to="/">Home</Link></div>} /></Route></Routes>
