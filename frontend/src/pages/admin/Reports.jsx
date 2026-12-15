import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errMsg } from '../../api'; import { Card, Field, Select, Btn, Alert, StatusBadge, Pager, Empty } from '../../ui'
const blank = { q: '', status: '', laboratory_id: '', species_id: '', date_from: '', date_to: '' }
export default function Reports({ pending }) {
  const nav = useNavigate(), [f, setF] = useState(blank), [page, setPage] = useState(1), [d, setD] = useState(null), [err, setErr] = useState(''), [labs, setLabs] = useState([]), [sp, setSp] = useState([])
  useEffect(() => { api.listLabs().then(r => setLabs(r.data)).catch(() => {}); api.listSpecies().then(r => setSp(r.data)).catch(() => {}) }, [])
  const load = () => { setErr(''); setD(null); (pending ? api.admin.pending : api.admin.reports)({ ...f, page, page_size: 10 }).then(r => setD(r.data)).catch(e => setErr(errMsg(e))) }
  useEffect(load, [page])
  const set = k => e => setF({ ...f, [k]: e.target.value })
  return <div className="space-y-4"><Card><form onSubmit={e => { e.preventDefault(); page === 1 ? load() : setPage(1) }} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
    <Field label="Search" placeholder="Reference, sample or batch code" value={f.q} onChange={set('q')} />
    {!pending && <Select label="Status" value={f.status} onChange={set('status')}><option value="">All</option>{['pending', 'verified', 'rejected', 'superseded', 'expired'].map(s => <option key={s}>{s}</option>)}</Select>}
    <Select label="Laboratory" value={f.laboratory_id} onChange={set('laboratory_id')}><option value="">All</option>{labs.map(l => <option key={l.id} value={l.id}>{l.name}</option>)}</Select>
    <Select label="Fish species" value={f.species_id} onChange={set('species_id')}><option value="">All</option>{sp.map(s => <option key={s.id} value={s.id}>{s.common_name}</option>)}</Select>
    <Field label="Tested from" type="date" value={f.date_from} onChange={set('date_from')} /><Field label="Tested to" type="date" value={f.date_to} onChange={set('date_to')} />
    <div className="flex items-end gap-2"><Btn>Apply filters</Btn><button type="button" onClick={() => { setF(blank); setPage(1); setTimeout(load) }} className="rounded-xl border px-3 py-2 text-sm">Reset</button></div></form></Card>
    <Alert>{err}</Alert>{!d && !err && <p className="text-slate-500">Loading…</p>}
    {d && (d.items.length ? <Card className="overflow-x-auto"><table className="w-full min-w-[900px] text-left text-sm"><thead className="text-slate-500"><tr>{['ID', 'Reference', 'Sample', 'Batch', 'Species', 'Supplier', 'Laboratory', 'Tested', 'Submitted', 'Status', ''].map(h => <th key={h} className="py-2 pr-3">{h}</th>)}</tr></thead><tbody>
      {d.items.map(r => <tr key={r.id} className="border-t border-slate-100 align-top"><td className="py-2 pr-3">#{r.id}</td><td className="pr-3">{r.report_reference}</td><td className="pr-3">{r.sample_id}</td><td className="pr-3">{r.batch_code}</td><td className="pr-3">{r.species}</td>
        <td className="pr-3">{r.supplier.business_name}<span className="block text-xs text-slate-500">{r.supplier.email}</span></td>
        <td className="pr-3">{r.laboratory.name}<span className="block text-xs text-slate-500">{r.laboratory.is_demo ? 'DEMO laboratory' : r.laboratory.accreditation ? `Accreditation verified: ${r.laboratory.accreditation.authority}` : 'Accreditation not verified'}</span></td>
        <td className="pr-3">{r.testing_date}</td><td className="pr-3">{r.submitted_at?.slice(0, 10) || '—'}</td><td className="pr-3"><StatusBadge s={r.status} /></td>
        <td><button onClick={() => nav(`/admin/reports/${r.id}`)} className="font-semibold text-teal-700 underline">Review</button></td></tr>)}</tbody></table><Pager d={d} onPage={setPage} /></Card> : <Empty>{pending ? 'No pending reports match.' : 'No reports match these filters.'}</Empty>)}</div>
}
