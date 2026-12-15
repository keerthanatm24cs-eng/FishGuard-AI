import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts'
import { api, errMsg } from '../../api'; import { Card, Alert, Stat, Empty } from '../../ui'
const COL = { pending: '#f59e0b', verified: '#10b981', rejected: '#ef4444', superseded: '#94a3b8', expired: '#64748b' }
const CARDS = [['Total users', 'users'], ['Suppliers', 'suppliers'], ['Customers', 'customers'], ['Fish batches', 'batches'], ['Lab reports', 'reports'], ['Pending reports', 'pending'], ['Verified reports', 'verified'], ['Rejected reports', 'rejected'], ['Laboratories', 'laboratories']]
const Box = ({ title, children }) => <Card><h3 className="mb-2 text-sm font-semibold">{title}</h3><div className="h-56">{children}</div></Card>
export default function Overview() {
  const [d, setD] = useState(null), [err, setErr] = useState('')
  useEffect(() => { api.admin.dashboard().then(r => setD(r.data)).catch(e => setErr(errMsg(e))) }, [])
  if (err) return <Alert>{err}</Alert>; if (!d) return <p className="text-slate-500">Loading…</p>
  const t = d.totals, st = Object.entries(d.report_status).filter(([, v]) => v > 0).map(([name, value]) => ({ name, value }))
  return <div className="space-y-4">
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">{CARDS.map(([l, k]) => <Stat key={k} label={l} value={t[k]} />)}</div>
    <div className="grid gap-4 md:grid-cols-2">
      <Box title="Report status distribution">{st.length ? <ResponsiveContainer><PieChart><Pie isAnimationActive={false} data={st} dataKey="value" nameKey="name" outerRadius={75} label>{st.map(x => <Cell key={x.name} fill={COL[x.name]} />)}</Pie><Legend /><Tooltip /></PieChart></ResponsiveContainer> : <Empty>No reports yet.</Empty>}</Box>
      <Box title="Verified vs rejected"><ResponsiveContainer><BarChart data={[{ name: 'Verified', value: t.verified }, { name: 'Rejected', value: t.rejected }]}><XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="value">{[COL.verified, COL.rejected].map(c => <Cell key={c} fill={c} />)}</Bar></BarChart></ResponsiveContainer></Box>
      <Box title="Monthly batch registrations"><ResponsiveContainer><BarChart data={d.monthly}><XAxis dataKey="month" tick={{ fontSize: 10 }} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="batches" fill="#0891b2" /></BarChart></ResponsiveContainer></Box>
      <Box title="Monthly report submissions"><ResponsiveContainer><BarChart data={d.monthly}><XAxis dataKey="month" tick={{ fontSize: 10 }} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="reports" fill="#0d9488" /></BarChart></ResponsiveContainer></Box></div>
    <Card><h3 className="mb-2 font-semibold">Recent activity</h3>{d.recent_activity.length ? <ul className="divide-y text-sm">{d.recent_activity.map(a => <li key={a.id} className="flex flex-wrap justify-between gap-2 py-1.5"><span><b>{a.action}</b> <span className="break-all text-slate-500">{a.description}</span></span><span className="text-xs text-slate-400">user {a.actor_id ?? '—'} · {a.at?.slice(0, 16).replace('T', ' ')}</span></li>)}</ul> : <Empty>No activity yet.</Empty>}</Card></div>
}
