import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { ErrorBox, ProductImage, Spinner, btnPrimary, useToast } from '../components/ui'
import { money } from '../lib/format'
import { useAuth } from '../state/AuthContext'
import { useCart } from '../state/CartContext'

export default function ProductPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const cart = useCart()
  const toast = useToast()
  const [product, setProduct] = useState(null)
  const [qty, setQty] = useState(1)
  const [error, setError] = useState('')

  useEffect(() => { api.product(id).then(setProduct).catch((e) => setError(e.message)) }, [id])
  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!product) return <Spinner />
  const canBuy = (!user || user.role === 'customer') && product.stock > 0

  return (
    <div className="grid gap-8 md:grid-cols-2">
      <ProductImage src={product.image_url} alt={product.name} className="aspect-square w-full rounded-3xl" />
      <div className="space-y-4">
        <Link to="/shop" className="text-sm text-emerald-700 hover:underline">← Back to shop</Link>
        <p className="text-sm text-slate-500">{product.category.name} · sold by <b>{product.vendor.store_name}</b></p>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">{product.name}</h1>
        <div className="flex items-baseline gap-3">
          <span className="text-3xl font-extrabold">{money(product.price)}</span>
          {product.mrp && Number(product.mrp) > Number(product.price) && <span className="text-slate-400 line-through">MRP {money(product.mrp)}</span>}
        </div>
        <p className="text-slate-600">{product.description}</p>
        <p className={`text-sm font-medium ${product.stock ? 'text-emerald-700' : 'text-rose-600'}`}>{product.stock ? `${product.stock} in stock` : 'Out of stock'}</p>
        {canBuy && (
          <div className="flex gap-3">
            <input aria-label="Quantity" type="number" min="1" max={product.stock} value={qty}
              onChange={(e) => setQty(Math.max(1, Math.min(product.stock, Number(e.target.value) || 1)))}
              className="w-20 rounded-lg border border-slate-300 px-3 py-2" />
            <button className={btnPrimary} onClick={() => { cart.add(product, qty); toast.show('Added to cart') }}>Add to cart</button>
          </div>
        )}
      </div>
      {toast.view}
    </div>
  )
}
