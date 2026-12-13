import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, errMsg } from '../api'; import { useAuth } from '../auth'; import { Btn, Field, Pass, Alert, Card } from '../ui'
const Shell = ({ title, children }) => <div className="mx-auto max-w-md px-4 py-12"><Card><h1 className="mb-4 font-display text-2xl font-bold">{title}</h1>{children}</Card></div>
export function Login() {
  const [f, setF] = useState({ email: '', password: '' }), [err, setErr] = useState(''), [busy, setBusy] = useState(false), a = useAuth(), nav = useNavigate()
  const go = async e => { e.preventDefault(); setBusy(true); setErr(''); try { const { data } = await api.login(f); a.login(data.access_token, data.role); nav(`/${data.role}`) } catch (x) { setErr(errMsg(x)) } setBusy(false) }
  return <Shell title="Log in"><form onSubmit={go} className="space-y-4"><Alert>{a.expired ? 'Your session expired. Please log in again.' : ''}</Alert>
    <Field label="Email" type="email" required value={f.email} onChange={e => setF({ ...f, email: e.target.value })} /><Pass label="Password" required value={f.password} onChange={e => setF({ ...f, password: e.target.value })} />
    <Alert>{err}</Alert><Btn busy={busy} className="w-full">Log in</Btn><p className="text-sm">New here? <Link className="text-teal-700 underline" to="/register">Create an account</Link></p></form></Shell>
}
export function Register() {
  const [f, setF] = useState({ email: '', password: '', confirm: '', role: 'customer', business_name: '' }), [err, setErr] = useState(''), [ok, setOk] = useState(false), [busy, setBusy] = useState(false)
  const set = k => e => setF({ ...f, [k]: e.target.value })
  const go = async e => { e.preventDefault(); setErr('')
    if (f.password.length < 10) return setErr('Password must be at least 10 characters.')
    if (f.password !== f.confirm) return setErr('Passwords do not match.')
    if (f.role === 'supplier' && !f.business_name.trim()) return setErr('Business name is required for suppliers.')
    setBusy(true); try { await api.register({ email: f.email, password: f.password, role: f.role, business_name: f.role === 'supplier' ? f.business_name : null }); setOk(true) } catch (x) { setErr(errMsg(x)) } setBusy(false) }
  if (ok) return <Shell title="Account created"><Alert kind="ok">Your account is ready.</Alert><Link to="/login" className="mt-4 inline-block font-semibold text-teal-700 underline">Continue to log in</Link></Shell>
  return <Shell title="Create your account"><form onSubmit={go} className="space-y-4">
    <div className="grid grid-cols-2 gap-2" role="radiogroup">{['customer', 'supplier'].map(r => <button type="button" key={r} onClick={() => setF({ ...f, role: r })} className={`rounded-lg border px-3 py-2 text-sm font-semibold capitalize ${f.role === r ? 'border-teal-600 bg-teal-50 text-teal-800' : 'border-slate-300'}`}>{r}</button>)}</div>
    <Field label="Email" type="email" required value={f.email} onChange={set('email')} />{f.role === 'supplier' && <Field label="Business name" required value={f.business_name} onChange={set('business_name')} />}
    <Pass label="Password (min. 10 characters)" required value={f.password} onChange={set('password')} /><Pass label="Confirm password" required value={f.confirm} onChange={set('confirm')} />
    <Alert>{err}</Alert><Btn busy={busy} className="w-full">Register</Btn><p className="text-xs text-slate-500">Administrator accounts cannot be created here.</p></form></Shell>
}
