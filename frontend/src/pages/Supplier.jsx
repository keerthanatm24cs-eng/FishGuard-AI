import { useEffect, useState } from 'react'
import { api, errMsg, BASE } from '../api'; import { Card, Field, Select, Btn, Alert } from '../ui'
const UNITS = ['mg/kg', 'µg/kg', 'ug/g', 'ng/g', 'ppm', 'ppb', 'g/kg']
const row = () => ({ substance: 'Hg', value: '', unit: 'mg/kg', arsenic_form: '' })
export default function Supplier() {
  const [species, setSpecies] = useState(null), [labs, setLabs] = useState(null), [batches, setB] = useState(null), [err, setErr] = useState(''), [msg, setMsg] = useState(''), [qr, setQr] = useState({}), [subs, setSubs] = useState([]), [busy, setBusy] = useState(false)
  const [nb, setNb] = useState({ species_id: '', source_location: '' })
  const [rp, setRp] = useState({ batch_id: '', laboratory_id: '', report_reference: '', sample_id: '', testing_date: '', method: '' }), [ms, setMs] = useState([row()])
  const load = () => api.listBatches().then(r => setB(r.data)).catch(e => setErr(errMsg(e))); useEffect(() => { load(); api.listSpecies().then(r => setSpecies(r.data)).catch(e => { setSpecies([]); setErr('Could not load fish species: ' + errMsg(e)) }); api.listLabs().then(r => setLabs(r.data)).catch(e => { setLabs([]); setErr('Could not load laboratories: ' + errMsg(e)) }) }, [])
  const run = fn => async e => { e.preventDefault(); setErr(''); setMsg(''); setBusy(true); try { await fn() } catch (x) { setErr(errMsg(x)) } setBusy(false) }
  const createBatch = run(async () => { const { data } = await api.createBatch({ species_id: +nb.species_id, source_location: nb.source_location }); setMsg(`Batch registered: ${data.batch_code}`); load() })
  const upload = run(async () => {
    const used = ms.filter(m => m.value !== ''); if (!used.length) throw { response: { data: { detail: 'Enter at least one measurement.' }, status: 0 } }
    if (used.some(m => m.substance === 'As' && !m.arsenic_form)) throw { response: { data: { detail: 'Select total or inorganic for each arsenic result.' }, status: 0 } }
    const { data } = await api.uploadReport({ ...rp, batch_id: +rp.batch_id, laboratory_id: +rp.laboratory_id, measurements: used.map(m => ({ substance: m.substance, value: +m.value, unit: m.unit, arsenic_form: m.substance === 'As' ? m.arsenic_form : null })) })
    setSubs([{ id: data.id, status: data.status, ref: rp.report_reference, batch: rp.batch_id }, ...subs]); setMsg(`Report #${data.id} submitted. Status: ${data.status}. An administrator must verify it.`) })
  const upDoc = async (id, f) => { if (!f) return; setErr(''); setMsg(''); try { await api.uploadDoc(id, f); setMsg(`Document attached to report #${id}. Attaching a document does not verify the report.`) } catch (x) { setErr(errMsg(x)) } }
  const makeQr = async b => { try { const { data } = await api.makeQr(b.id); setQr({ ...qr, [b.id]: data }) } catch (x) { setErr(errMsg(x)) } }
  const sr = k => e => setRp({ ...rp, [k]: e.target.value }), setM = (i, k) => e => setMs(ms.map((m, j) => j === i ? { ...m, [k]: e.target.value } : m))
  return <div className="mx-auto max-w-5xl space-y-5 px-4 py-10"><h1 className="font-display text-3xl font-bold">Supplier dashboard</h1><Alert>{err}</Alert><Alert kind="ok">{msg}</Alert>
    <div className="grid gap-4 md:grid-cols-2">
      <Card><h2 className="mb-3 font-semibold">Register a batch</h2><form onSubmit={createBatch} className="space-y-3">
        <Select label="Fish species" required value={nb.species_id} onChange={e => setNb({ ...nb, species_id: e.target.value })} disabled={!species?.length}><option value="">{species === null ? 'Loading…' : species.length ? 'Select…' : 'No species available'}</option>{(species || []).map(x => <option key={x.id} value={x.id}>{x.common_name}{x.scientific_name ? ` (${x.scientific_name})` : ''}</option>)}</Select><Field label="Source / catch location" required minLength="2" value={nb.source_location} onChange={e => setNb({ ...nb, source_location: e.target.value })} /><Btn busy={busy}>Register batch</Btn>
        {species && !species.length && <p className="text-xs text-slate-500">No species are in the catalogue yet. Run <code>python -m app.seed</code> or ask an administrator.</p>}</form></Card>
      <Card><h2 className="mb-3 font-semibold">Your batches</h2>{!batches ? <p className="text-sm text-slate-500">Loading…</p> : !batches.length ? <p className="text-sm text-slate-500">No batches yet.</p> :
        <ul className="space-y-3 text-sm">{batches.map(b => <li key={b.id} className="border-b border-slate-100 pb-2"><div className="flex items-center justify-between"><span><b>{b.batch_code}</b> · {b.species} <span className="text-slate-400">(id {b.id})</span></span><button onClick={() => makeQr(b)} className="text-teal-700 underline">{qr[b.id] ? 'Refresh QR' : 'Generate QR'}</button></div>
          {qr[b.id] && <div className="mt-2 flex items-center gap-3"><img src={BASE + qr[b.id].png} alt={`QR for ${b.batch_code}`} className="h-28 w-28" /><span className="break-all text-xs text-slate-500">{qr[b.id].url}</span></div>}</li>)}</ul>}</Card></div>
    <Card><h2 className="mb-3 font-semibold">Submit a laboratory report</h2><form onSubmit={upload} className="space-y-3"><div className="grid gap-3 sm:grid-cols-3">
      <Select label="Batch" required value={rp.batch_id} onChange={sr('batch_id')}><option value="">Select…</option>{(batches || []).map(b => <option key={b.id} value={b.id}>{b.batch_code}</option>)}</Select>
      <div><Select label="Laboratory" required value={rp.laboratory_id} onChange={sr('laboratory_id')} disabled={!labs?.length}><option value="">{labs === null ? 'Loading…' : labs.length ? 'Select…' : 'No laboratories available'}</option>{(labs || []).map(l => <option key={l.id} value={l.id}>{l.name}</option>)}</Select>
        <p className="mt-1 text-xs text-slate-500">{labs?.find(l => String(l.id) === String(rp.laboratory_id))?.accreditation || (rp.laboratory_id ? 'Accreditation not recorded' : '')}</p></div>
      <Field label="Report reference" required value={rp.report_reference} onChange={sr('report_reference')} />
      <Field label="Sample ID" required value={rp.sample_id} onChange={sr('sample_id')} /><Field label="Testing date" type="date" required value={rp.testing_date} onChange={sr('testing_date')} /><Field label="Analytical method" required value={rp.method} onChange={sr('method')} placeholder="e.g. ICP-MS" /></div>
      <p className="text-sm font-medium">Measurements from the report (leave blank any metal that was not tested)</p>
      {ms.map((m, i) => <div key={i} className="grid grid-cols-2 gap-2 sm:grid-cols-4"><Select aria-label="Substance" value={m.substance} onChange={setM(i, 'substance')}>{['Hg', 'Pb', 'Cd', 'As'].map(s => <option key={s}>{s}</option>)}</Select>
        <Field aria-label="Value" type="number" step="any" min="0" placeholder="Value" value={m.value} onChange={setM(i, 'value')} /><Select aria-label="Unit" value={m.unit} onChange={setM(i, 'unit')}>{UNITS.map(u => <option key={u}>{u}</option>)}</Select>
        {m.substance === 'As' ? <Select aria-label="Arsenic form" value={m.arsenic_form} onChange={setM(i, 'arsenic_form')}><option value="">Form…</option><option value="total">Total</option><option value="inorganic">Inorganic</option></Select> : <span />}</div>)}
      <div className="flex gap-3"><button type="button" onClick={() => setMs([...ms, row()])} className="text-sm text-teal-700 underline">Add measurement</button><Btn busy={busy}>Submit report</Btn></div></form></Card>
    <Card><h2 className="mb-2 font-semibold">Reports submitted this session</h2>{subs.length ? <ul className="text-sm">{subs.map(s => <li key={s.id}>#{s.id} · {s.ref} · {s.status} · <label className="cursor-pointer text-teal-700 underline">Attach PDF/image<input type="file" accept=".pdf,.png,.jpg,.jpeg" className="hidden" onChange={e => upDoc(s.id, e.target.files[0])} /></label></li>)}</ul> : <p className="text-sm text-slate-500">None yet.</p>}
      <p className="mt-2 text-xs text-slate-500">The backend has no endpoint to list reports, so verification status and rejection reasons can’t be fetched after you leave this page.</p></Card></div>
}
