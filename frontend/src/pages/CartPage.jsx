import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { Empty, ErrorBox, Field, ProductImage, btnPrimary, card, input } from '../components/ui'
import { groupByVendor } from '../lib/cart'
import { money } from '../lib/format'
import { useAuth } from '../state/AuthContext'
import { useCart } from '../state/CartContext'

export default function CartPage() {
  const cart = useCart()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [address, setAddress] = useState('')
  const [method, setMethod] = useState('cod')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (cart.items.length === 0) return <Empty>Your cart is empty. <Link to="/shop" className="font-semibold text-emerald-700">Start shopping</Link></Empty>
  const groups = groupByVendor(cart.items)

  async function placeOrder(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const order = await api.checkout({
        items: cart.items.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
        shipping_address: address, payment_method: method,
      })
      cart.clear()
      navigate('/orders', { state: { placed: order.id } })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-slate-900">Your cart</h1>
        {groups.length > 1 && (
          <p className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800 ring-1 ring-emerald-200">
            Your order will be split into <b>{groups.length} shipments</b>, one per store. You pay once.
          </p>
        )}
        {groups.map((g) => (
          <section key={g.vendor_id} className={card}>
            <header className="flex justify-between border-b border-slate-100 px-4 py-3 text-sm">
              <span className="font-semibold text-slate-900">{g.store_name}</span>
              <span className="text-slate-500">Subtotal {money(g.subtotal)}</span>
            </header>
            <ul className="divide-y divide-slate-100">
              {g.items.map((i) => (
                <li key={i.product_id} className="flex items-center gap-3 px-4 py-3">
                  <ProductImage src={i.image_url} alt={i.name} className="h-14 w-14 rounded-lg" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-slate-900">{i.name}</p>
                    <p className="text-xs text-slate-500">{money(i.price)} each</p>
                  </div>
                  <div className="flex items-center rounded-lg ring-1 ring-slate-200">
                    <button aria-label={`Decrease ${i.name}`} onClick={() => cart.setQty(i.product_id, i.quantity - 1)} className="px-3 py-1 text-lg">−</button>
                    <span className="w-8 text-center text-sm font-semibold">{i.quantity}</span>
                    <button aria-label={`Increase ${i.name}`} disabled={i.quantity >= i.stock} onClick={() => cart.setQty(i.product_id, i.quantity + 1)} className="px-3 py-1 text-lg disabled:opacity-30">+</button>
                  </div>
                  <span className="w-20 text-right text-sm font-semibold">{money(Number(i.price) * i.quantity)}</span>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>

      <aside className={`${card} h-fit space-y-4 p-5 lg:sticky lg:top-24`}>
        <h2 className="text-lg font-semibold">Checkout</h2>
        <div className="flex justify-between text-sm"><span className="text-slate-500">Items</span><span>{cart.count}</span></div>
        <div className="flex justify-between text-lg font-bold"><span>Total</span><span>{money(cart.total)}</span></div>
        {!user ? (
          <Link to="/login" state={{ from: '/cart' }} className={`${btnPrimary} w-full`}>Log in to check out</Link>
        ) : user.role !== 'customer' ? (
          <p className="text-sm text-slate-500">Only customer accounts can place orders.</p>
        ) : (
          <form onSubmit={placeOrder} className="space-y-4">
            <ErrorBox>{error}</ErrorBox>
            <Field label="Delivery address">
              <textarea required minLength={10} rows={3} value={address} onChange={(e) => setAddress(e.target.value)} className={input} placeholder="House no, street, area, city" />
            </Field>
            <fieldset className="space-y-2 text-sm">
              <legend className="mb-1 font-medium text-slate-700">Payment</legend>
              <label className="flex items-center gap-2"><input type="radio" name="pay" checked={method === 'cod'} onChange={() => setMethod('cod')} className="accent-emerald-600" /> Cash on delivery</label>
              <label className="flex items-center gap-2"><input type="radio" name="pay" checked={method === 'mock_online'} onChange={() => setMethod('mock_online')} className="accent-emerald-600" /> Pay online (demo, no real charge)</label>
            </fieldset>
            <button disabled={busy} className={`${btnPrimary} w-full py-3`}>{busy ? 'Placing order…' : `Place order · ${money(cart.total)}`}</button>
          </form>
        )}
      </aside>
    </div>
  )
}
