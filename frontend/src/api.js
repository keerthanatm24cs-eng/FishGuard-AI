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
export const api = {
  register: b => http.post('/api/auth/register', b), login: b => http.post('/api/auth/login', b),
  listLabs: () => http.get('/api/laboratories'),
  createBatch: b => http.post('/api/batches', b), listBatches: () => http.get('/api/batches'),
  uploadReport: b => http.post('/api/laboratory/reports', b),
  verify: (id, b) => http.post(`/api/admin/reports/${id}/verify`, b), addLimit: b => http.post('/api/admin/limits', b),
  contamination: id => http.get(`/api/batches/${id}/contamination`), makeQr: id => http.post(`/api/batches/${id}/qr`),
  trace: t => http.get(`/api/public/trace/${encodeURIComponent(t)}`),
}
export const addRecent = x => { const l = JSON.parse(localStorage.getItem('fg_recent') || '[]').filter(r => r.value !== x.value); localStorage.setItem('fg_recent', JSON.stringify([x, ...l].slice(0, 8))) }
export const getRecent = () => JSON.parse(localStorage.getItem('fg_recent') || '[]')
