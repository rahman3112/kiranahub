const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })

export const money = (v) => (v === null || v === undefined ? '—' : inr.format(Number(v)))

export function timeAgo(iso, now = Date.now()) {
  const mins = Math.round((now - new Date(iso).getTime()) / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins} min ago`
  const hours = Math.round(mins / 60)
  if (hours < 24) return `${hours} h ago`
  return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
}

export const dateTime = (iso) => new Date(iso).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })

export const PLATFORM_STYLE = {
  blinkit: 'bg-yellow-300 text-yellow-950',
  zepto: 'bg-purple-600 text-white',
  instamart: 'bg-orange-500 text-white',
}

export const STATUS_STYLE = {
  placed: 'bg-sky-100 text-sky-700', accepted: 'bg-indigo-100 text-indigo-700', shipped: 'bg-amber-100 text-amber-800',
  delivered: 'bg-emerald-100 text-emerald-700', cancelled: 'bg-slate-200 text-slate-600',
  pending: 'bg-amber-100 text-amber-800', approved: 'bg-emerald-100 text-emerald-700', rejected: 'bg-rose-100 text-rose-700',
  settled: 'bg-emerald-100 text-emerald-700', void: 'bg-slate-200 text-slate-600', paid: 'bg-emerald-100 text-emerald-700',
}

export const NEXT_STATUS = { placed: ['accepted', 'cancelled'], accepted: ['shipped', 'cancelled'], shipped: ['delivered'] }
