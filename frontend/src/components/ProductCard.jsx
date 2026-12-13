import { Link } from 'react-router-dom'
import { money } from '../lib/format'
import { ProductImage } from './ui'

export default function ProductCard({ product, onAdd, canBuy }) {
  const off = product.mrp && Number(product.mrp) > Number(product.price)
    ? Math.round((1 - Number(product.price) / Number(product.mrp)) * 100) : null
  return (
    <article className="flex flex-col overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200 transition hover:-translate-y-0.5 hover:shadow-md">
      <Link to={`/product/${product.id}`} className="relative block">
        <ProductImage src={product.image_url} alt={product.name} className="aspect-square w-full" />
        {off && <span className="absolute left-2 top-2 rounded-full bg-emerald-600 px-2 py-0.5 text-xs font-bold text-white">{off}% off</span>}
      </Link>
      <div className="flex flex-1 flex-col gap-1 p-3">
        <p className="text-xs text-slate-400">{product.vendor.store_name}</p>
        <Link to={`/product/${product.id}`} className="line-clamp-2 text-sm font-semibold text-slate-900 hover:text-emerald-700">{product.name}</Link>
        <div className="mt-auto flex items-baseline gap-2 pt-2">
          <span className="font-bold text-slate-900">{money(product.price)}</span>
          {off && <span className="text-xs text-slate-400 line-through">{money(product.mrp)}</span>}
        </div>
        {product.stock === 0 ? (
          <button disabled className="mt-2 rounded-lg bg-slate-200 py-2 text-sm font-semibold text-slate-500">Out of stock</button>
        ) : canBuy ? (
          <button onClick={() => onAdd(product)} className="mt-2 rounded-lg bg-emerald-600 py-2 text-sm font-semibold text-white hover:bg-emerald-500">Add to cart</button>
        ) : null}
        {product.stock > 0 && product.stock <= 5 && <p className="text-xs font-medium text-amber-600">Only {product.stock} left</p>}
      </div>
    </article>
  )
}
