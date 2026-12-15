import { useState } from 'react'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
export const Card = ({ children, className = '' }) => <div className={`rounded-2xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>{children}</div>
export const Btn = ({ busy, children, className = '', ...p }) => <button {...p} disabled={busy || p.disabled} className={`inline-flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-500 disabled:opacity-50 ${className}`}>{busy && <Loader2 className="h-4 w-4 animate-spin" />}{children}</button>
const inp = 'mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-200'
export const Field = ({ label, ...p }) => <label className="block text-sm font-medium text-slate-700">{label}<input {...p} className={inp} /></label>
export const Select = ({ label, children, ...p }) => <label className="block text-sm font-medium text-slate-700">{label}<select {...p} className={inp}>{children}</select></label>
export const Pass = ({ label, ...p }) => { const [v, setV] = useState(false); return <label className="block text-sm font-medium text-slate-700">{label}<div className="relative"><input {...p} type={v ? 'text' : 'password'} className={inp + ' pr-10'} /><button type="button" aria-label="Toggle password visibility" onClick={() => setV(!v)} className="absolute right-2 top-3 text-slate-500">{v ? <EyeOff size={18} /> : <Eye size={18} />}</button></div></label> }
export const Alert = ({ kind = 'error', children }) => children ? <div role="alert" className={`rounded-lg p-3 text-sm ${kind === 'error' ? 'bg-red-50 text-red-800' : 'bg-emerald-50 text-emerald-800'}`}>{children}</div> : null
const CAT = { within_limit: ['Within applicable limit', 'bg-emerald-100 text-emerald-800'], above_limit: ['Above applicable limit', 'bg-red-100 text-red-800'], inconclusive: ['Inconclusive', 'bg-amber-100 text-amber-800'], not_tested: ['Not tested', 'bg-slate-200 text-slate-700'], insufficient_information: ['Insufficient information', 'bg-amber-100 text-amber-800'] }
const NAMES = { Hg: 'Mercury (Hg)', Pb: 'Lead (Pb)', Cd: 'Cadmium (Cd)', As: 'Arsenic (As)' }
export function Results({ c }) {
  if (c.status === 'no_verified_report') return <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-900"><p className="font-semibold">{c.message}</p><p className="mt-1 text-sm">This does not mean the batch is safe or unsafe. Report states on file: {c.report_states?.length ? c.report_states.join(', ') : 'none'}.</p></div>
  return <div className="space-y-3">
    <div className="rounded-xl bg-teal-50 p-4 text-sm text-teal-900"><b>Verified report {c.report.reference}</b> · {c.report.laboratory} · tested {c.report.testing_date} · method {c.report.method}<br />{c.report.scope}</div>
    <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-slate-500"><tr><th className="py-2">Contaminant</th><th>Measured</th><th>Applicable limit</th><th>Result</th></tr></thead><tbody>
      {c.results.map((r, i) => <tr key={i} className="border-t border-slate-100 align-top">
        <td className="py-2 font-medium">{NAMES[r.substance]}{r.arsenic_form && <span className="block text-xs text-slate-500">{r.arsenic_form} arsenic</span>}</td>
        <td>{r.measured != null ? `${r.measured} ${r.unit}` : 'Not tested'}</td>
        <td>{r.limit ? <>{r.limit.mg_per_kg} mg/kg<span className="block text-xs text-slate-500">{r.limit.jurisdiction} · from {r.limit.effective_date}<br />{r.limit.source}</span></> : <span className="text-slate-500">Data unavailable</span>}</td>
        <td><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${CAT[r.category][1]}`}>{CAT[r.category][0]}</span><span className="mt-1 block text-xs text-slate-500">{r.note}</span></td></tr>)}
    </tbody></table></div></div>
}

export const Stat = ({ label, value }) => <div className="rounded-2xl border border-slate-200 bg-white p-4"><p className="text-xs uppercase tracking-wide text-slate-500">{label}</p><p className="mt-1 font-display text-3xl font-bold">{value ?? '—'}</p></div>
const SB = { pending: 'bg-amber-100 text-amber-800', verified: 'bg-emerald-100 text-emerald-800', rejected: 'bg-red-100 text-red-800' }
export const StatusBadge = ({ s }) => <span className={`rounded-full px-2 py-0.5 text-xs font-semibold capitalize ${SB[s] || 'bg-slate-200 text-slate-700'}`}>{s}</span>
export const Empty = ({ children }) => <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">{children}</p>
export const Pager = ({ d, onPage }) => { const pages = Math.max(1, Math.ceil(d.total / d.page_size)); return <div className="flex items-center justify-between pt-3 text-sm"><span className="text-slate-500">{d.total} result{d.total === 1 ? '' : 's'}</span><div className="flex items-center gap-2"><button disabled={d.page <= 1} onClick={() => onPage(d.page - 1)} className="rounded border px-3 py-1 disabled:opacity-40">Previous</button><span>Page {d.page} of {pages}</span><button disabled={d.page >= pages} onClick={() => onPage(d.page + 1)} className="rounded border px-3 py-1 disabled:opacity-40">Next</button></div></div> }
export const Confirm = ({ title, children, onConfirm, onCancel, busy, label = 'Confirm' }) => <div role="dialog" aria-modal="true" aria-label={title} className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"><div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl"><h2 className="font-display text-xl font-bold">{title}</h2><div className="mt-2 text-sm text-slate-600">{children}</div><div className="mt-5 flex justify-end gap-2"><button onClick={onCancel} className="rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold">Cancel</button><Btn busy={busy} onClick={onConfirm}>{label}</Btn></div></div></div>
