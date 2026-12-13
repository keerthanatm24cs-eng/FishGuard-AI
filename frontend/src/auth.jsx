import { createContext, useContext, useState, useEffect } from 'react'
import { Navigate } from 'react-router-dom'
const Ctx = createContext(); export const useAuth = () => useContext(Ctx)
export function AuthProvider({ children }) {
  const [s, setS] = useState({ token: localStorage.getItem('fg_token'), role: localStorage.getItem('fg_role') })
  const [expired, setExpired] = useState(false)
  const login = (token, role) => { localStorage.setItem('fg_token', token); localStorage.setItem('fg_role', role); setS({ token, role }); setExpired(false) }
  const logout = () => { localStorage.removeItem('fg_token'); localStorage.removeItem('fg_role'); setS({ token: null, role: null }) }
  useEffect(() => { const h = () => { logout(); setExpired(true) }; window.addEventListener('fg-expired', h); return () => window.removeEventListener('fg-expired', h) }, [])
  return <Ctx.Provider value={{ ...s, login, logout, expired }}>{children}</Ctx.Provider>
}
export function Guard({ role, children }) {
  const a = useAuth()
  if (!a.token) return <Navigate to="/login" replace />
  return a.role === role ? children : <Navigate to={`/${a.role}`} replace />
}
