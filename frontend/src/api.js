import axios from 'axios'
export const BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const http = axios.create({ baseURL: BASE, timeout: 15000 })
http.interceptors.request.use(c => { const t = localStorage.getItem('fg_token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c })
http.interceptors.response.use(r => r, e => {
  if (e.response?.status === 401 && localStorage.getItem('fg_token')) window.dispatchEvent(new Event('fg-expired'))
  return Promise.reject(e)
})
export const errMsg = e => {
  if (!e.response) return `Cannot reach the server at ${BASE}. Is the backend running?`
  const d = e.response.data?.detail
  return Array.isArray(d) ? d.map(x => `${(x.loc || []).slice(1).join('.')}: ${x.msg}`).join('; ') : d || `Request failed (${e.response.status})`
}
export const clean = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v != null))
export const api = {
  register: b => http.post('/api/auth/register', b), login: b => http.post('/api/auth/login', b),
  listSpecies: () => http.get('/api/species'),
  listLabs: () => http.get('/api/laboratories'),
  createBatch: b => http.post('/api/batches', b), listBatches: () => http.get('/api/batches'),
  uploadReport: b => http.post('/api/laboratory/reports', b),
  verify: (id, b) => http.post(`/api/admin/reports/${id}/verify`, b), addLimit: b => http.post('/api/admin/limits', b),
  contamination: id => http.get(`/api/batches/${id}/contamination`), makeQr: id => http.post(`/api/batches/${id}/qr`),
  uploadDoc: (id, file) => { const f = new FormData(); f.append('file', file); return http.post(`/api/laboratory/reports/${id}/documents`, f) },
  admin: {
    dashboard: () => http.get('/api/admin/dashboard'), reports: p => http.get('/api/admin/reports', { params: clean(p) }), pending: p => http.get('/api/admin/reports/pending', { params: clean(p) }),
    report: id => http.get(`/api/admin/reports/${id}`), approve: id => http.post(`/api/admin/reports/${id}/verify`, { decision: 'verified' }),
    reject: (id, reason) => http.post(`/api/admin/reports/${id}/reject`, { reason }), correct: (id, b) => http.post(`/api/admin/reports/${id}/correct`, b),
    docFile: id => http.get(`/api/documents/${id}/file`, { responseType: 'blob' }),
    labs: p => http.get('/api/admin/laboratories', { params: clean(p) }), createLab: b => http.post('/api/admin/laboratories', b), updateLab: (id, b) => http.put(`/api/admin/laboratories/${id}`, b),
    audit: p => http.get('/api/admin/audit-logs', { params: clean(p) }), limits: () => http.get('/api/admin/limits'),
  },
  trace: t => http.get(`/api/public/trace/${encodeURIComponent(t)}`),
}
export const addRecent = x => { const l = JSON.parse(localStorage.getItem('fg_recent') || '[]').filter(r => r.value !== x.value); localStorage.setItem('fg_recent', JSON.stringify([x, ...l].slice(0, 8))) }
export const getRecent = () => JSON.parse(localStorage.getItem('fg_recent') || '[]')
