import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Field, Btn, Alert } from '../ui'
export default function Scan() {
  const ref = useRef(), nav = useNavigate(), [err, setErr] = useState(''), [v, setV] = useState('')
  const go = raw => { const t = raw.trim().split('/trace/').pop().split(/[?#]/)[0]; if (t) nav('/trace/' + t) }
  const supported = 'BarcodeDetector' in window
  useEffect(() => { if (!supported) return; let stream, stop = false
    ;(async () => { try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } }); ref.current.srcObject = stream; await ref.current.play()
      const det = new window.BarcodeDetector({ formats: ['qr_code'] })
      const loop = async () => { if (stop) return; try { const r = await det.detect(ref.current); if (r[0]) return go(r[0].rawValue) } catch {} setTimeout(loop, 300) }; loop()
    } catch { setErr('Camera unavailable or permission denied. Use manual entry below.') } })()
    return () => { stop = true; stream?.getTracks().forEach(t => t.stop()) } }, [])
  return <div className="mx-auto max-w-xl space-y-4 px-4 py-10"><h1 className="font-display text-3xl font-bold">Scan a batch QR code</h1>
    {supported ? <video ref={ref} muted playsInline className="w-full rounded-2xl bg-slate-900" /> : <Alert>Live camera scanning isn’t supported in this browser. Paste the code or link below.</Alert>}
    <Alert>{err}</Alert>
    <Card><form onSubmit={e => { e.preventDefault(); go(v) }} className="space-y-3"><Field label="QR link or token" value={v} onChange={e => setV(e.target.value)} placeholder="Paste the link under the QR code" /><Btn>Open batch report</Btn></form></Card></div>
}
