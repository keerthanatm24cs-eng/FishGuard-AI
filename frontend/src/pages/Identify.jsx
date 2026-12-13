import { useState } from 'react'
import { Card, Btn, Alert } from '../ui'
export default function Identify() {
  const [src, setSrc] = useState(null)
  return <div className="mx-auto max-w-xl space-y-4 px-4 py-10"><h1 className="font-display text-3xl font-bold">Identify a fish species</h1>
    <Alert kind="error">AI identification is pending model integration. The backend has no identification endpoint yet, so no prediction is made or shown.</Alert>
    <Card className="space-y-3"><input type="file" accept="image/*" capture="environment" onChange={e => e.target.files[0] && setSrc(URL.createObjectURL(e.target.files[0]))} className="text-sm" />
      {src && <img src={src} alt="Selected fish" className="max-h-72 rounded-xl" />}<Btn disabled>Identify species (unavailable)</Btn></Card>
    <p className="text-sm text-slate-600">A photo can only help name the species. It can never show mercury, lead, cadmium or arsenic levels. Those come from laboratory reports.</p></div>
}
