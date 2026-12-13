import { useEffect, useState } from 'react'
import { api } from '../api/client'
import ProductCard from '../components/ProductCard'
import { Empty, ErrorBox, Spinner, input, useToast } from '../components/ui'
import { useAuth } from '../state/AuthContext'
import { useCart } from '../state/CartContext'

export default function ShopPage() {
  const { user } = useAuth()
  const cart = useCart()
  const toast = useToast()
  const [categories, setCategories] = useState([])
  const [filters, setFilters] = useState({ q: '', category: '', sort: 'newest', min_price: '', max_price: '' })
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load(f) {
    setLoading(true)
    setError('')
    try { setProducts(await api.products(f)) } catch (e) { setError(e.message) } finally { setLoading(false) }
  }
  useEffect(() => { load(filters); api.categories().then(setCategories).catch(() => {}) }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const update = (patch, reload = true) => {
    const next = { ...filters, ...patch }
    setFilters(next)
    if (reload) load(next)
  }
  const canBuy = !user || user.role === 'customer'

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Shop from local stores</h1>
        <p className="text-sm text-slate-500">Products from independent vendors. One checkout, split automatically per store.</p>
      </div>
      <form onSubmit={(e) => { e.preventDefault(); load(filters) }} className="flex flex-col gap-3 rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:flex-row sm:items-end">
        <label className="flex-1 text-xs font-medium text-slate-500">Search
          <input aria-label="Search products" value={filters.q} onChange={(e) => update({ q: e.target.value }, false)} placeholder="Search products" className={`${input} mt-1`} />
        </label>
        <label className="text-xs font-medium text-slate-500">Min ₹<input aria-label="Min price" type="number" min="0" value={filters.min_price} onChange={(e) => update({ min_price: e.target.value }, false)} className={`${input} mt-1 sm:w-24`} /></label>
        <label className="text-xs font-medium text-slate-500">Max ₹<input aria-label="Max price" type="number" min="0" value={filters.max_price} onChange={(e) => update({ max_price: e.target.value }, false)} className={`${input} mt-1 sm:w-24`} /></label>
        <label className="text-xs font-medium text-slate-500">Sort
          <select aria-label="Sort" value={filters.sort} onChange={(e) => update({ sort: e.target.value })} className={`${input} mt-1`}>
            <option value="newest">Newest</option><option value="price_asc">Price: low to high</option>
            <option value="price_desc">Price: high to low</option><option value="name">Name</option>
          </select>
        </label>
        <button className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500">Search</button>
      </form>
      <div className="flex gap-2 overflow-x-auto pb-1">
        {[{ slug: '', name: 'All' }, ...categories].map((c) => (
          <button key={c.slug} onClick={() => update({ category: c.slug })}
            className={`whitespace-nowrap rounded-full px-4 py-1.5 text-sm font-medium ring-1 transition ${filters.category === c.slug ? 'bg-emerald-600 text-white ring-emerald-600' : 'bg-white text-slate-600 ring-slate-200 hover:ring-emerald-300'}`}>
            {c.name}
          </button>
        ))}
      </div>
      <ErrorBox>{error}</ErrorBox>
      {loading ? <Spinner /> : products.length === 0 ? <Empty>No products found.</Empty> : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
          {products.map((p) => <ProductCard key={p.id} product={p} canBuy={canBuy}
            onAdd={(prod) => { cart.add(prod); toast.show(`Added ${prod.name} to cart`) }} />)}
        </div>
      )}
      {toast.view}
    </div>
  )
}
