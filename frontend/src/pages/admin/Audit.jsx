import { useEffect, useState } from 'react'
import { api, errMsg } from '../../api'; import { Card, Field, Btn, Alert, Pager, Empty } from '../../ui'
export default function Audit() {
  const [f, setF] = useState({ action: '', actor_id: '', date_from: '', date_to: '' }), [page, setPage] = useState(1), [d, setD] = useState(null), [err, setErr] = useState('')
  const load = () => { setErr(''); api.admin.audit({ ...f, page, page_size: 20 }).then(r => setD(r.data)).catch(e => setErr(errMsg(e))) }; useEffect(load, [page])
  const set = k => e => setF({ ...f, [k]: e.target.value })
  return <div className="space-y-4"><Card><form onSubmit={e => { e.preventDefault(); page === 1 ? load() : setPage(1) }} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5"><Field label="Action" placeholder="e.g. report_verified" value={f.action} onChange={set('action')} /><Field label="User ID" type="number" min="1" value={f.actor_id} onChange={set('actor_id')} /><Field label="From" type="date" value={f.date_from} onChange={set('date_from')} /><Field label="To" type="date" value={f.date_to} onChange={set('date_to')} /><div className="flex items-end"><Btn>Filter</Btn></div></form></Card>
    <Alert>{err}</Alert><p className="text-xs text-slate-500">Audit logs are read-only. Entries cannot be edited or deleted through the application.</p>
    {!d ? <p className="text-slate-500">Loading…</p> : d.items.length ? <Card className="overflow-x-auto"><table className="w-full min-w-[700px] text-left text-sm"><thead className="text-slate-500"><tr><th className="py-2 pr-3">Time</th><th className="pr-3">User</th><th className="pr-3">Action</th><th>Description</th></tr></thead><tbody>
      {d.items.map(a => <tr key={a.id} className="border-t border-slate-100 align-top"><td className="py-2 pr-3 whitespace-nowrap">{a.at?.slice(0, 19).replace('T', ' ')}</td><td className="pr-3">{a.actor_id ?? '—'}<span className="block text-xs text-slate-500">{a.actor_email}</span></td><td className="pr-3 font-medium">{a.action}</td><td className="break-all text-slate-600">{a.description}</td></tr>)}</tbody></table><Pager d={d} onPage={setPage} /></Card> : <Empty>No audit entries match.</Empty>}</div>
}
