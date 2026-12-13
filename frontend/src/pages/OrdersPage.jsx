import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { api } from '../api/client'
import { Badge, Empty, ErrorBox, Spinner, card } from '../components/ui'
import { dateTime, money } from '../lib/format'

export function OrderCard({ order, showCustomer = false }) {
  return (
    <article className={card}>
      <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-5 py-3">
        <div>
          <p className="font-semibold text-slate-900">Order #{order.id}</p>
          <p className="text-xs text-slate-500">{dateTime(order.created_at)}{showCustomer && order.customer_name ? ` · ${order.customer_name}` : ''}</p>
        </div>
        <div className="text-right">
          <p className="font-bold">{money(order.total_amount)}</p>
          {order.payment && <p className="text-xs text-slate-500">{order.payment.method === 'cod' ? 'Cash on delivery' : 'Paid online'} · <Badge status={order.payment.status} /></p>}
        </div>
      </header>
      <div className="divide-y divide-slate-100">
        {order.vendor_orders.map((vo) => (
          <div key={vo.id} className="px-5 py-3">
            <div className="mb-1 flex items-center justify-between">
              <span className="text-sm font-semibold text-slate-700">{vo.vendor.store_name}</span>
              <Badge status={vo.status} />
            </div>
            <ul className="text-sm text-slate-600">
              {vo.items.map((i) => <li key={i.product_id} className="flex justify-between"><span>{i.quantity} × {i.product_name}</span><span>{money(i.line_total)}</span></li>)}
            </ul>
          </div>
        ))}
      </div>
      <p className="px-5 pb-3 text-xs text-slate-400">Deliver to: {order.shipping_address}</p>
    </article>
  )
}

export default function OrdersPage() {
  const location = useLocation()
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.myOrders().then(setOrders).catch((e) => setError(e.message)) }, [])

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-slate-900">My orders</h1>
      {location.state?.placed && <p role="status" className="rounded-xl bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 ring-1 ring-emerald-200">Order #{location.state.placed} placed. Each store will update its part of the order.</p>}
      <ErrorBox>{error}</ErrorBox>
      {!orders ? <Spinner /> : orders.length === 0 ? <Empty>No orders yet.</Empty> : orders.map((o) => <OrderCard key={o.id} order={o} />)}
    </div>
  )
}
