import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, errMsg, addRecent } from '../api'; import { Card, Alert, Results } from '../ui'
export default function Trace() {
  const { token } = useParams(), [d, setD] = useState(null), [err, setErr] = useState('')
  useEffect(() => { setD(null); setErr(''); api.trace(token).then(r => { setD(r.data); addRecent({ type: 'trace', value: token, label: `${r.data.batch_code} · ${r.data.species}` }) }).catch(e => setErr(e.response?.status === 404 ? 'This QR code is not valid or is no longer active.' : errMsg(e))) }, [token])
  return <div className="mx-auto max-w-3xl space-y-4 px-4 py-10">
    {err && <Alert>{err}</Alert>}{!d && !err && <p className="text-slate-500">Loading batch…</p>}
    {d && <><Card><h1 className="font-display text-2xl font-bold">{d.species} · {d.batch_code}</h1>
      <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3"><div><dt className="text-slate-500">Supplier</dt><dd>{d.supplier}</dd></div><div><dt className="text-slate-500">Source location</dt><dd>{d.source_location}</dd></div><div><dt className="text-slate-500">Registered</dt><dd>{d.registered_on}</dd></div></dl></Card>
      <Card><h2 className="mb-3 font-semibold">Laboratory results</h2><Results c={d.contamination} /></Card>
      <p className="text-xs text-slate-500">{d.disclaimer}</p></>}</div>
}
