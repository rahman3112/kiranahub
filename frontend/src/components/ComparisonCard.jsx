import { money, PLATFORM_STYLE, timeAgo } from '../lib/format'
import { ProductImage } from './ui'

export default function ComparisonCard({ item }) {
  return (
    <article className="flex flex-col overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
      <div className="flex gap-4 p-4">
        <ProductImage src={item.image_url} alt={item.name} className="h-20 w-20 shrink-0 rounded-xl" />
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">{item.brand} · {item.size}</p>
          <h3 className="font-semibold leading-snug text-slate-900">{item.name}</h3>
          {item.lowest_price && (
            <p className="mt-1 text-sm text-slate-600">
              Cheapest on <span className="font-semibold text-emerald-700">{item.lowest_platform}</span> at{' '}
              <span className="font-bold text-slate-900">{money(item.lowest_price)}</span>
              {item.max_saving && Number(item.max_saving) > 0 && (
                <span className="ml-2 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-700">save up to {money(item.max_saving)}</span>
              )}
            </p>
          )}
        </div>
      </div>
      <ul className="divide-y divide-slate-100 border-t border-slate-100">
        {item.prices.map((p) => (
          <li key={p.platform.slug} data-testid={`price-${p.platform.slug}`}
            className={`flex items-center gap-3 px-4 py-2.5 text-sm ${p.is_lowest ? 'bg-emerald-50' : ''}`}>
            <span className={`w-24 shrink-0 rounded-md px-2 py-1 text-center text-xs font-bold ${PLATFORM_STYLE[p.platform.slug] ?? 'bg-slate-200'}`}>
              {p.platform.name}
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-baseline gap-x-2">
                <span className={`font-bold ${p.in_stock ? 'text-slate-900' : 'text-slate-400 line-through'}`}>{money(p.price)}</span>
                {p.mrp && Number(p.mrp) > Number(p.price) && <span className="text-xs text-slate-400 line-through">{money(p.mrp)}</span>}
                {p.discount_percent && <span className="text-xs font-semibold text-emerald-700">{p.discount_percent}% off</span>}
                {p.is_lowest && <span className="rounded bg-emerald-600 px-1.5 py-0.5 text-[10px] font-bold uppercase text-white">Lowest</span>}
              </div>
              <p className="text-xs text-slate-400">
                {p.in_stock ? <>In stock{p.delivery_minutes ? ` · ${p.delivery_minutes} min delivery` : ''}</> : <span className="font-medium text-rose-600">Out of stock</span>}
                {' · '}updated {timeAgo(p.fetched_at)}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </article>
  )
}
