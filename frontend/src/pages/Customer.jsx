import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, errMsg, addRecent, getRecent } from '../api'; import { Card, Field, Btn, Alert, Results } from '../ui'
export default function Customer() {
  const [id, setId] = useState(''), [tok, setTok] = useState(''), [res, setRes] = useState(null), [err, setErr] = useState(''), [busy, setBusy] = useState(false), nav = useNavigate()
  const search = async e => { e.preventDefault(); setBusy(true); setErr(''); setRes(null)
    try { const { data } = await api.contamination(id); setRes({ id, data }); addRecent({ type: 'batch', value: id, label: `Batch #${id}` }) } catch (x) { setErr(x.response?.status === 404 ? 'No batch with that ID.' : errMsg(x)) } setBusy(false) }
  return <div className="mx-auto max-w-4xl space-y-5 px-4 py-10"><h1 className="font-display text-3xl font-bold">Your seafood dashboard</h1>
    <div className="grid gap-4 md:grid-cols-2">
      <Card><h2 className="mb-2 font-semibold">Open a batch by QR token</h2><form onSubmit={e => { e.preventDefault(); nav('/trace/' + tok.trim().split('/trace/').pop()) }} className="space-y-3"><Field label="Token or link" value={tok} onChange={e => setTok(e.target.value)} required /><div className="flex gap-2"><Btn>Open</Btn><Link to="/scan" className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold">Scan QR</Link></div></form></Card>
      <Card><h2 className="mb-2 font-semibold">Look up laboratory status by numeric batch ID</h2><form onSubmit={search} className="space-y-3"><Field label="Batch ID" type="number" min="1" value={id} onChange={e => setId(e.target.value)} required /><Btn busy={busy}>Check</Btn></form>
        <p className="mt-2 text-xs text-slate-500">This route returns lab results only. Species and supplier details appear through the QR page.</p></Card></div>
    <Alert>{err}</Alert>{res && <Card><h2 className="mb-3 font-semibold">Batch #{res.id}</h2><Results c={res.data} /></Card>}
    <Card><h2 className="mb-2 font-semibold">Recent searches</h2>{getRecent().length ? <ul className="space-y-1 text-sm">{getRecent().map(r => <li key={r.value}>{r.type === 'trace' ? <Link className="text-teal-700 underline" to={'/trace/' + r.value}>{r.label}</Link> : r.label}</li>)}</ul> : <p className="text-sm text-slate-500">Nothing yet. Scan a QR code to begin.</p>}</Card></div>
}
