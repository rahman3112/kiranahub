import { useEffect, useState } from 'react'
import { STATUS_STYLE } from '../lib/format'

export const input = 'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-100'
export const btn = 'inline-flex items-center justify-center gap-1.5 rounded-lg px-4 py-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50'
export const btnPrimary = `${btn} bg-emerald-600 text-white hover:bg-emerald-500`
export const btnGhost = `${btn} text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50`
export const btnDanger = `${btn} text-rose-700 ring-1 ring-rose-200 hover:bg-rose-50`
export const card = 'rounded-2xl bg-white shadow-sm ring-1 ring-slate-200'

export function Field({ label, children, hint }) {
  return (
    <label className="block text-sm font-medium text-slate-700">
      <span className="mb-1 block">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs font-normal text-slate-400">{hint}</span>}
    </label>
  )
}

export function Badge({ status, children }) {
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${STATUS_STYLE[status] ?? 'bg-slate-100 text-slate-600'}`}>{children ?? status}</span>
}

export function ErrorBox({ children }) {
  if (!children) return null
  return <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700 ring-1 ring-rose-200">{children}</p>
}

export function Spinner() {
  return <div className="flex justify-center py-16" aria-label="Loading"><div className="h-8 w-8 animate-spin rounded-full border-4 border-emerald-100 border-t-emerald-600" /></div>
}

export function Empty({ children }) {
  return <div className="rounded-2xl border-2 border-dashed border-slate-200 px-4 py-14 text-center text-slate-500">{children}</div>
}

export function Modal({ title, onClose, children }) {
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/50 p-4 backdrop-blur-sm sm:items-center" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
        <h2 className="mb-4 text-lg font-semibold text-slate-900">{title}</h2>
        {children}
      </div>
    </div>
  )
}

export function useToast() {
  const [toast, setToast] = useState(null)
  useEffect(() => {
    if (!toast) return undefined
    const t = setTimeout(() => setToast(null), 3500)
    return () => clearTimeout(t)
  }, [toast])
  const view = toast && (
    <div role="status" className={`fixed bottom-4 left-1/2 z-50 -translate-x-1/2 rounded-xl px-4 py-3 text-sm text-white shadow-lg ${toast.error ? 'bg-rose-600' : 'bg-slate-900'}`}>
      {toast.message}
    </div>
  )
  return { show: (message, error = false) => setToast({ message, error }), view }
}

export function ProductImage({ src, alt, className = '' }) {
  const [failed, setFailed] = useState(false)
  if (!src || failed) {
    return <div className={`flex items-center justify-center bg-gradient-to-br from-emerald-50 to-lime-100 text-3xl ${className}`} aria-label={alt}>🛒</div>
  }
  return <img src={src} alt={alt} onError={() => setFailed(true)} className={`object-cover ${className}`} />
}

export function Tabs({ tabs, active, onChange }) {
  return (
    <div className="flex gap-1 overflow-x-auto rounded-xl bg-slate-100 p-1" role="tablist">
      {tabs.map(([key, label]) => (
        <button key={key} role="tab" aria-selected={active === key} onClick={() => onChange(key)}
          className={`whitespace-nowrap rounded-lg px-4 py-2 text-sm font-medium transition ${active === key ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-800'}`}>
          {label}
        </button>
      ))}
    </div>
  )
}
