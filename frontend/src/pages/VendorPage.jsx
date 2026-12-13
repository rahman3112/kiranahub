import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import ProductForm from '../components/ProductForm'
import { Badge, Empty, ErrorBox, Modal, ProductImage, Tabs, btnDanger, btnGhost, btnPrimary, card, useToast } from '../components/ui'
import { NEXT_STATUS, dateTime, money } from '../lib/format'
import { useAuth } from '../state/AuthContext'

function Stat({ label, value }) {
  return <div className={`${card} p-4`}><p className="text-xs uppercase tracking-wide text-slate-400">{label}</p><p className="mt-1 text-2xl font-bold text-slate-900">{value}</p></div>
}

export default function VendorPage() {
  const { user, refreshUser } = useAuth()
  const status = user.vendor?.status
  const [tab, setTab] = useState('products')
  const [products, setProducts] = useState([])
  const [orders, setOrders] = useState([])
  const [earnings, setEarnings] = useState([])
  const [categories, setCategories] = useState([])
  const [dialog, setDialog] = useState(null)
  const [error, setError] = useState('')
  const toast = useToast()

  const load = useCallback(async () => {
    try {
      const [p, o, e, c] = await Promise.all([api.vendorProducts(), api.vendorOrders(), api.vendorEarnings(), api.categories()])
      setProducts(p); setOrders(o); setEarnings(e); setCategories(c)
    } catch (err) { setError(err.message) }
  }, [])

  useEffect(() => { refreshUser().catch(() => {}) }, [refreshUser])
  useEffect(() => { if (status === 'approved') load() }, [status, load])

  if (status !== 'approved') {
    return (
      <div className={`${card} mx-auto max-w-lg p-8 text-center`}>
        <Badge status={status} />
        <h1 className="mt-3 text-2xl font-bold">{user.vendor?.store_name}</h1>
        <p className="mt-2 text-slate-600">{status === 'rejected' ? 'Your store application was not approved. Contact support for details.' : 'Thanks for registering! An admin will review your store shortly. You can add products once approved.'}</p>
        <button onClick={() => refreshUser()} className={`${btnGhost} mt-4`}>Check again</button>
      </div>
    )
  }

  async function save(data) {
    if (dialog.product) await api.editProduct(dialog.product.id, data)
    else await api.addProduct(data)
    toast.show(dialog.product ? 'Product updated' : 'Product added')
    setDialog(null)
    load()
  }

  async function remove(p) {
    if (!window.confirm(`Delete ${p.name}?`)) return
    try { await api.deleteProduct(p.id); toast.show('Product deleted'); load() } catch (e) { toast.show(e.message, true) }
  }

  async function move(vo, next) {
    try { await api.setOrderStatus(vo.id, next); toast.show(`Order #${vo.order_id} marked ${next}`); load() } catch (e) { toast.show(e.message, true) }
  }

  const sum = (rows, key, pred = () => true) => rows.filter(pred).reduce((s, r) => s + Number(r[key]), 0)
  const open = orders.filter((o) => ['placed', 'accepted', 'shipped'].includes(o.status)).length

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-2xl font-bold text-slate-900">{user.vendor.store_name}</h1><p className="text-sm text-slate-500">Vendor dashboard</p></div>
        <button className={btnPrimary} onClick={() => setDialog({})}>+ Add product</button>
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Products" value={products.filter((p) => p.is_active).length} />
        <Stat label="Open orders" value={open} />
        <Stat label="Payout pending" value={money(sum(earnings, 'payout_amount', (e) => e.settlement_status === 'pending'))} />
        <Stat label="Paid out" value={money(sum(earnings, 'payout_amount', (e) => e.settlement_status === 'settled'))} />
      </div>
      <ErrorBox>{error}</ErrorBox>
      <Tabs tabs={[['products', 'Products'], ['orders', `Orders (${orders.length})`], ['earnings', 'Earnings']]} active={tab} onChange={setTab} />

      {tab === 'products' && (products.length === 0 ? <Empty>No products yet. Add your first one.</Empty> : (
        <div className={`${card} overflow-x-auto`}>
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500"><tr><th className="p-3">Product</th><th className="p-3">Category</th><th className="p-3">Price</th><th className="p-3">Stock</th><th className="p-3" /></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {products.map((p) => (
                <tr key={p.id} className={p.is_active ? '' : 'opacity-50'}>
                  <td className="p-3"><div className="flex items-center gap-3"><ProductImage src={p.image_url} alt={p.name} className="h-10 w-10 rounded-lg" /><span className="font-medium">{p.name}{!p.is_active && ' (hidden)'}</span></div></td>
                  <td className="p-3 text-slate-500">{p.category.name}</td>
                  <td className="p-3">{money(p.price)}</td>
                  <td className={`p-3 font-semibold ${p.stock === 0 ? 'text-rose-600' : p.stock <= 5 ? 'text-amber-600' : ''}`}>{p.stock}</td>
                  <td className="space-x-2 whitespace-nowrap p-3 text-right">
                    <button className={btnGhost} onClick={() => setDialog({ product: p })}>Edit</button>
                    <button className={btnDanger} onClick={() => remove(p)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}

      {tab === 'orders' && (orders.length === 0 ? <Empty>No orders yet.</Empty> : (
        <div className="space-y-3">
          {orders.map((vo) => (
            <article key={vo.id} className={`${card} p-4`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div><p className="font-semibold">Order #{vo.order_id} · {vo.customer_name}</p><p className="text-xs text-slate-500">{dateTime(vo.created_at)} · {vo.shipping_address}</p></div>
                <Badge status={vo.status} />
              </div>
              <ul className="mt-2 text-sm text-slate-600">{vo.items.map((i) => <li key={i.product_id}>{i.quantity} × {i.product_name} · {money(i.line_total)}</li>)}</ul>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-sm">
                <span>Subtotal {money(vo.subtotal)} · you receive <b>{money(vo.commission?.payout_amount)}</b> after {Math.round(Number(vo.commission?.rate) * 100)}% commission</span>
                <div className="space-x-2">
                  {(NEXT_STATUS[vo.status] ?? []).map((next) => (
                    <button key={next} onClick={() => move(vo, next)} className={next === 'cancelled' ? btnDanger : btnPrimary}>
                      {next === 'cancelled' ? 'Cancel' : `Mark ${next}`}
                    </button>
                  ))}
                </div>
              </div>
            </article>
          ))}
        </div>
      ))}

      {tab === 'earnings' && (earnings.length === 0 ? <Empty>No earnings yet.</Empty> : (
        <div className={`${card} overflow-x-auto`}>
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500"><tr><th className="p-3">Sub-order</th><th className="p-3">Gross</th><th className="p-3">Commission</th><th className="p-3">Your payout</th><th className="p-3">Status</th></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {earnings.map((e) => (
                <tr key={e.id}><td className="p-3">#{e.vendor_order_id}</td><td className="p-3">{money(e.gross_amount)}</td><td className="p-3 text-slate-500">{money(e.commission_amount)} ({Math.round(Number(e.rate) * 100)}%)</td><td className="p-3 font-semibold">{money(e.payout_amount)}</td><td className="p-3"><Badge status={e.settlement_status} /></td></tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}

      {dialog && (
        <Modal title={dialog.product ? 'Edit product' : 'Add product'} onClose={() => setDialog(null)}>
          <ProductForm initial={dialog.product} categories={categories} onSubmit={save} onCancel={() => setDialog(null)} />
        </Modal>
      )}
      {toast.view}
    </div>
  )
}
