import { useEffect, useState } from 'react'
import { api } from '../api/client'
import ComparisonCard from '../components/ComparisonCard'
import { Empty, ErrorBox, Spinner, input } from '../components/ui'

const EMPTY = { q: '', category: '', platform: '', in_stock_only: false, max_price: '', sort: 'price_asc' }

export default function ComparePage() {
  const [filters, setFilters] = useState(EMPTY)
  const [results, setResults] = useState([])
  const [meta, setMeta] = useState({ platforms: [], categories: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load(f) {
    setLoading(true)
    setError('')
    try { setResults(await api.compare(f)) } catch (e) { setError(e.message) } finally { setLoading(false) }
  }

  useEffect(() => {
    load(EMPTY)
    Promise.all([api.platforms(), api.compareCategories()])
      .then(([platforms, categories]) => setMeta({ platforms, categories })).catch(() => {})
  }, [])

  const set = (k) => (e) => {
    const value = e.target.type === 'checkbox' ? e.target.checked : e.target.value
    const next = { ...filters, [k]: value }
    setFilters(next)
    if (k !== 'q' && k !== 'max_price') load(next)
  }

  const totalSaving = results.reduce((s, r) => s + Number(r.max_saving ?? 0), 0)

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-600 via-green-600 to-lime-500 px-6 py-10 text-white shadow-lg sm:px-10">
        <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">Same groceries. Lowest price.</h1>
        <p className="mt-2 max-w-xl text-emerald-50">Compare Blinkit, Zepto and Swiggy Instamart side by side: price, discount, stock and delivery time.</p>
        <form onSubmit={(e) => { e.preventDefault(); load(filters) }} className="mt-6 flex max-w-2xl gap-2">
          <input aria-label="Search groceries" value={filters.q} onChange={set('q')} placeholder="Try “amul milk”, “atta”, “maggi”"
            className="flex-1 rounded-xl border-0 px-4 py-3 text-slate-900 shadow focus:outline-none focus:ring-4 focus:ring-white/40" />
          <button className="rounded-xl bg-slate-900 px-5 py-3 font-semibold text-white hover:bg-slate-800">Compare</button>
        </form>
      </section>

      <div className="flex flex-wrap items-end gap-3 rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
        <label className="text-xs font-medium text-slate-500">Category
          <select aria-label="Category" value={filters.category} onChange={set('category')} className={`${input} mt-1`}>
            <option value="">All</option>
            {meta.categories.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <label className="text-xs font-medium text-slate-500">Platform
          <select aria-label="Platform" value={filters.platform} onChange={set('platform')} className={`${input} mt-1`}>
            <option value="">All platforms</option>
            {meta.platforms.map((p) => <option key={p.slug} value={p.slug}>{p.name}</option>)}
          </select>
        </label>
        <label className="text-xs font-medium text-slate-500">Max price (₹)
          <input aria-label="Max price" type="number" min="0" value={filters.max_price} onChange={set('max_price')}
            onBlur={() => load(filters)} className={`${input} mt-1 w-28`} />
        </label>
        <label className="text-xs font-medium text-slate-500">Sort by
          <select aria-label="Sort" value={filters.sort} onChange={set('sort')} className={`${input} mt-1`}>
            <option value="price_asc">Price: low to high</option>
            <option value="price_desc">Price: high to low</option>
            <option value="saving_desc">Biggest saving</option>
            <option value="relevance">Relevance</option>
          </select>
        </label>
        <label className="flex items-center gap-2 pb-2 text-sm text-slate-700">
          <input type="checkbox" checked={filters.in_stock_only} onChange={set('in_stock_only')} className="h-4 w-4 accent-emerald-600" />
          In stock only
        </label>
        <p className="ml-auto pb-2 text-sm text-slate-500">{results.length} products{totalSaving > 0 && <> · up to <b className="text-emerald-700">₹{totalSaving.toFixed(0)}</b> to save</>}</p>
      </div>

      <ErrorBox>{error}</ErrorBox>
      {loading ? <Spinner /> : results.length === 0 ? <Empty>No matching products. Try another search.</Empty> : (
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {results.map((item) => <ComparisonCard key={item.id} item={item} />)}
        </div>
      )}
    </div>
  )
}
