import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, errMsg } from '../api'; import { Card, Field, Select, Btn, Alert, Empty } from '../ui'
import Overview from './admin/Overview'; import Reports from './admin/Reports'; import Labs from './admin/Labs'; import Audit from './admin/Audit'
const TABS = [['overview', 'Overview'], ['pending', 'Pending reports'], ['reports', 'All reports'], ['labs', 'Laboratories'], ['audit', 'Audit logs'], ['limits', 'Regulatory limits']]
function Limits() {
  const [err, setErr] = useState(''), [msg, setMsg] = useState(''), [busy, setBusy] = useState(false), [list, setList] = useState(null)
  const [l, setL] = useState({ substance: 'Hg', arsenic_form: '', food_category: 'fish', jurisdiction: '', limit_mg_per_kg: '', source: '', effective_date: '' }), sl = k => e => setL({ ...l, [k]: e.target.value })
  const load = () => api.admin.limits().then(r => setList(r.data)).catch(e => setErr(errMsg(e))); useEffect(() => { load() }, [])
  const add = async e => { e.preventDefault(); setErr(''); setMsg(''); setBusy(true); try { const { data } = await api.addLimit({ ...l, arsenic_form: l.substance === 'As' ? l.arsenic_form || null : null, limit_mg_per_kg: +l.limit_mg_per_kg }); setMsg(`Limit #${data.id} saved.`); load() } catch (x) { setErr(errMsg(x)) } setBusy(false) }
  return <div className="space-y-4"><Alert>{err}</Alert><Alert kind="ok">{msg}</Alert>
    <Card><h2 className="mb-3 font-semibold">Add a regulatory limit</h2><form onSubmit={add} className="space-y-3"><div className="grid grid-cols-2 gap-3 md:grid-cols-3">
      <Select label="Substance" value={l.substance} onChange={sl('substance')}>{['Hg', 'Pb', 'Cd', 'As'].map(s => <option key={s}>{s}</option>)}</Select>
      {l.substance === 'As' ? <Select label="Arsenic form" required value={l.arsenic_form} onChange={sl('arsenic_form')}><option value="">Select…</option><option value="total">Total</option><option value="inorganic">Inorganic</option></Select> : <span />}
      <Field label="Food category" required value={l.food_category} onChange={sl('food_category')} /><Field label="Jurisdiction" required placeholder="IN-FSSAI" value={l.jurisdiction} onChange={sl('jurisdiction')} />
      <Field label="Limit (mg/kg)" type="number" step="any" min="0" required value={l.limit_mg_per_kg} onChange={sl('limit_mg_per_kg')} /><Field label="Effective date" type="date" required value={l.effective_date} onChange={sl('effective_date')} /></div>
      <Field label="Official source citation" required minLength="5" value={l.source} onChange={sl('source')} /><Btn busy={busy}>Save limit</Btn><p className="text-xs text-slate-500">Enter only values copied from the cited official document.</p></form></Card>
    <Card className="overflow-x-auto"><h2 className="mb-2 font-semibold">Limits on record</h2>{!list ? <p className="text-sm text-slate-500">Loading…</p> : list.length ? <table className="w-full min-w-[600px] text-left text-sm"><tbody>{list.map(x => <tr key={x.id} className="border-t border-slate-100"><td className="py-2 pr-3">{x.substance}{x.arsenic_form && ` (${x.arsenic_form})`}</td><td className="pr-3">{x.food_category}</td><td className="pr-3">{x.jurisdiction}</td><td className="pr-3">{x.limit_mg_per_kg} mg/kg</td><td className="pr-3">from {x.effective_date}</td><td className="text-slate-500">{x.source}</td></tr>)}</tbody></table> : <Empty>No regulatory limits yet. Until sourced limits are added, comparisons show “Data unavailable”.</Empty>}</Card></div>
}
export default function Admin() {
  const [sp, setSp] = useSearchParams(), tab = TABS.some(t => t[0] === sp.get('tab')) ? sp.get('tab') : 'overview'
  return <div className="mx-auto max-w-6xl space-y-5 px-4 py-10"><h1 className="font-display text-3xl font-bold">Administrator dashboard</h1>
    <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-slate-200">{TABS.map(([k, n]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setSp({ tab: k })} className={`whitespace-nowrap px-4 py-2 text-sm font-semibold ${tab === k ? 'border-b-2 border-teal-600 text-teal-700' : 'text-slate-500 hover:text-slate-800'}`}>{n}</button>)}</div>
    {tab === 'overview' && <Overview />}{tab === 'pending' && <Reports pending key="p" />}{tab === 'reports' && <Reports key="a" />}{tab === 'labs' && <Labs />}{tab === 'audit' && <Audit />}{tab === 'limits' && <Limits />}</div>
}
