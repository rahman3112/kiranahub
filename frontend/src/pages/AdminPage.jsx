import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import { Badge, Empty, ErrorBox, ProductImage, Tabs, btnDanger, btnGhost, btnPrimary, card, input, useToast } from '../components/ui'
import { dateTime, money } from '../lib/format'
import { OrderCard } from './OrdersPage'

export default function AdminPage() {
  const [tab, setTab] = useState('vendors')
  const [data, setData] = useState({ vendors: [], products: [], categories: [], orders: [], settlements: [] })
  const [newCategory, setNewCategory] = useState('')
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')
  const toast = useToast()

  const load = useCallback(async () => {
    try {
      const [vendors, products, categories, orders, settlements] = await Promise.all([
        api.adminVendors(), api.adminProducts(), api.categories(), api.adminOrders(), api.settlements()])
      setData({ vendors, products, categories, orders, settlements })
    } catch (e) { setError(e.message) }
  }, [])
  useEffect(() => { load() }, [load])

  const run = async (fn, message) => {
    try { const result = await fn(); toast.show(typeof message === 'function' ? message(result) : message); load(); return result } catch (e) { toast.show(e.message, true) }
    return null
  }
  const pending = data.vendors.filter((v) => v.status === 'pending').length

  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold text-slate-900">Admin</h1><p className="text-sm text-slate-500">{data.vendors.length} vendors · {data.products.length} products · {data.orders.length} orders</p></div>
      <ErrorBox>{error}</ErrorBox>
      <Tabs active={tab} onChange={setTab} tabs={[['vendors', `Vendors${pending ? ` (${pending} pending)` : ''}`], ['products', 'Products'], ['categories', 'Categories'], ['orders', 'Orders'], ['settlements', 'Settlements'], ['prices', 'Price data']]} />

      {tab === 'vendors' && (
        <div className="space-y-3">
          {data.vendors.map((v) => (
            <article key={v.id} className={`${card} flex flex-wrap items-center justify-between gap-3 p-4`}>
              <div>
                <div className="flex items-center gap-2"><h3 className="font-semibold">{v.store_name}</h3><Badge status={v.status} /></div>
                <p className="text-sm text-slate-500">{v.owner_name} · {v.owner_email} · commission {Math.round(Number(v.commission_rate) * 100)}%</p>
                {v.description && <p className="text-sm text-slate-600">{v.description}</p>}
              </div>
              <div className="space-x-2">
                {v.status !== 'approved' && <button className={btnPrimary} onClick={() => run(() => api.decideVendor(v.id, 'approved'), `${v.store_name} approved`)}>Approve</button>}
                {v.status !== 'rejected' && <button className={btnDanger} onClick={() => run(() => api.decideVendor(v.id, 'rejected'), `${v.store_name} rejected`)}>Reject</button>}
              </div>
            </article>
          ))}
        </div>
      )}

      {tab === 'products' && (
        <div className={`${card} overflow-x-auto`}>
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500"><tr><th className="p-3">Product</th><th className="p-3">Vendor</th><th className="p-3">Price</th><th className="p-3">Stock</th><th className="p-3" /></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {data.products.map((p) => (
                <tr key={p.id} className={p.is_active ? '' : 'opacity-50'}>
                  <td className="p-3"><div className="flex items-center gap-3"><ProductImage src={p.image_url} alt={p.name} className="h-9 w-9 rounded-lg" />{p.name}</div></td>
                  <td className="p-3 text-slate-500">{p.vendor.store_name}</td><td className="p-3">{money(p.price)}</td><td className="p-3">{p.stock}</td>
                  <td className="space-x-2 whitespace-nowrap p-3 text-right">
                    <button className={btnGhost} onClick={() => run(() => api.adminEditProduct(p.id, { is_active: !p.is_active }), p.is_active ? 'Product hidden' : 'Product visible')}>{p.is_active ? 'Hide' : 'Show'}</button>
                    <button className={btnDanger} onClick={() => window.confirm(`Delete ${p.name}?`) && run(() => api.adminDeleteProduct(p.id), 'Product deleted')}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'categories' && (
        <div className={`${card} space-y-4 p-5`}>
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); run(() => api.addCategory(newCategory), 'Category added').then((r) => r && setNewCategory('')) }}>
            <input aria-label="New category" required minLength={2} value={newCategory} onChange={(e) => setNewCategory(e.target.value)} placeholder="New category name" className={input} />
            <button className={btnPrimary}>Add</button>
          </form>
          <ul className="divide-y divide-slate-100">
            {data.categories.map((c) => (
              <li key={c.id} className="flex items-center justify-between py-2"><span>{c.name} <span className="text-xs text-slate-400">/{c.slug}</span></span>
                <button className={btnDanger} onClick={() => run(() => api.deleteCategory(c.id), 'Category deleted')}>Delete</button></li>
            ))}
          </ul>
        </div>
      )}

      {tab === 'orders' && (data.orders.length === 0 ? <Empty>No orders yet.</Empty> : <div className="space-y-4">{data.orders.map((o) => <OrderCard key={o.id} order={o} />)}</div>)}

      {tab === 'settlements' && (
        <div className="space-y-3">
          <p className="text-sm text-slate-500">Each order is split per vendor. The platform keeps the vendor's commission rate; the rest is paid out once that vendor's part is <b>delivered</b>.</p>
          {data.settlements.length === 0 ? <Empty>No commissions yet.</Empty> : (
            <div className={`${card} overflow-x-auto`}>
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500"><tr><th className="p-3">Vendor</th><th className="p-3">Gross sales</th><th className="p-3">Commission earned</th><th className="p-3">Payout pending</th><th className="p-3">Paid out</th><th className="p-3" /></tr></thead>
                <tbody className="divide-y divide-slate-100">
                  {data.settlements.map((s) => (
                    <tr key={s.vendor_id}><td className="p-3 font-medium">{s.store_name}</td><td className="p-3">{money(s.gross)}</td><td className="p-3 text-emerald-700">{money(s.commission)}</td><td className="p-3">{money(s.payout_pending)}</td><td className="p-3">{money(s.payout_settled)}</td>
                      <td className="p-3 text-right"><button className={btnPrimary} onClick={() => run(() => api.settle(s.vendor_id), (r) => `Paid ${money(r.amount_paid)} to ${s.store_name}`)}>Settle delivered</button></td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === 'prices' && (
        <div className={`${card} space-y-4 p-5`}>
          <p className="text-sm text-slate-600">Runs every price collector, matches listings across platforms and updates prices. In production this also runs on a schedule.</p>
          <button className={btnPrimary} onClick={async () => setReport(await run(() => api.refreshPrices(), 'Prices refreshed'))}>Refresh prices now</button>
          {report && (
            <div className="rounded-xl bg-slate-50 p-4 text-sm">
              <p>Finished {dateTime(report.finished_at)} · {report.prices_upserted} prices updated · {report.products_upserted} new products</p>
              <ul className="mt-2 space-y-1">{report.collectors.map((c) => <li key={c.platform}><Badge status={c.status === 'ok' ? 'approved' : 'rejected'}>{c.status}</Badge> <span className="ml-2 capitalize">{c.platform}</span> {c.listings !== undefined && `· ${c.listings} listings`}{c.error && ` · ${c.error}`}</li>)}</ul>
            </div>
          )}
        </div>
      )}
      {toast.view}
    </div>
  )
}
