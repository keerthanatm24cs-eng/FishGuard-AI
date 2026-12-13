import { useState } from 'react'
import { api, errMsg } from '../api'; import { Card, Field, Select, Btn, Alert } from '../ui'
export default function Admin() {
  const [err, setErr] = useState(''), [msg, setMsg] = useState(''), [busy, setBusy] = useState(false)
  const [v, setV] = useState({ id: '', decision: 'verified', reason: '' })
  const [l, setL] = useState({ substance: 'Hg', arsenic_form: '', food_category: 'fish', jurisdiction: '', limit_mg_per_kg: '', source: '', effective_date: '' })
  const run = fn => async e => { e.preventDefault(); setErr(''); setMsg(''); setBusy(true); try { await fn() } catch (x) { setErr(errMsg(x)) } setBusy(false) }
  const verify = run(async () => { const { data } = await api.verify(v.id, { decision: v.decision, reason: v.reason || null }); setMsg(`Report #${data.id} is now ${data.status}.`) })
  const addLimit = run(async () => { const { data } = await api.addLimit({ ...l, arsenic_form: l.substance === 'As' ? l.arsenic_form || null : null, limit_mg_per_kg: +l.limit_mg_per_kg }); setMsg(`Limit #${data.id} saved.`) })
  const sl = k => e => setL({ ...l, [k]: e.target.value })
  return <div className="mx-auto max-w-5xl space-y-5 px-4 py-10"><h1 className="font-display text-3xl font-bold">Administrator dashboard</h1><Alert>{err}</Alert><Alert kind="ok">{msg}</Alert>
    <div className="grid gap-4 md:grid-cols-2">
      <Card><h2 className="mb-3 font-semibold">Verify or reject a report</h2><form onSubmit={verify} className="space-y-3"><Field label="Report ID" type="number" min="1" required value={v.id} onChange={e => setV({ ...v, id: e.target.value })} />
        <Select label="Decision" value={v.decision} onChange={e => setV({ ...v, decision: e.target.value })}><option value="verified">Verify</option><option value="rejected">Reject</option></Select>
        {v.decision === 'rejected' && <Field label="Rejection reason (required)" required value={v.reason} onChange={e => setV({ ...v, reason: e.target.value })} />}<Btn busy={busy}>Submit decision</Btn></form></Card>
      <Card><h2 className="mb-3 font-semibold">Add a regulatory limit</h2><form onSubmit={addLimit} className="space-y-3"><div className="grid grid-cols-2 gap-3">
        <Select label="Substance" value={l.substance} onChange={sl('substance')}>{['Hg', 'Pb', 'Cd', 'As'].map(s => <option key={s}>{s}</option>)}</Select>
        {l.substance === 'As' ? <Select label="Arsenic form" required value={l.arsenic_form} onChange={sl('arsenic_form')}><option value="">Select…</option><option value="total">Total</option><option value="inorganic">Inorganic</option></Select> : <span />}
        <Field label="Food category" required value={l.food_category} onChange={sl('food_category')} /><Field label="Jurisdiction" required placeholder="IN-FSSAI" value={l.jurisdiction} onChange={sl('jurisdiction')} />
        <Field label="Limit (mg/kg)" type="number" step="any" min="0" required value={l.limit_mg_per_kg} onChange={sl('limit_mg_per_kg')} /><Field label="Effective date" type="date" required value={l.effective_date} onChange={sl('effective_date')} /></div>
        <Field label="Official source citation" required minLength="5" value={l.source} onChange={sl('source')} /><Btn busy={busy}>Save limit</Btn><p className="text-xs text-slate-500">Enter only values copied from the cited official document.</p></form></Card></div>
    <Card><h2 className="font-semibold">Not available yet (backend endpoints missing)</h2><ul className="mt-2 list-disc pl-5 text-sm text-slate-600"><li>List pending reports (verify by report ID for now)</li><li>User, batch and report counts and charts</li><li>Species and laboratory management</li><li>Audit log viewer (entries are recorded but not exposed)</li></ul></Card></div>
}
