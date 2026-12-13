import { useState } from 'react'
import { ErrorBox, Field, btnGhost, btnPrimary, input } from './ui'

export default function ProductForm({ initial, categories, onSubmit, onCancel }) {
  const [v, setV] = useState(() => ({
    name: initial?.name ?? '', description: initial?.description ?? '', image_url: initial?.image_url ?? '',
    category_id: initial?.category.id ?? categories[0]?.id ?? '', price: initial?.price ?? '', mrp: initial?.mrp ?? '',
    stock: initial ? String(initial.stock) : '',
  }))
  const [error, setError] = useState('')
  const set = (k) => (e) => setV((s) => ({ ...s, [k]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setError('')
    try {
      await onSubmit({ ...v, category_id: Number(v.category_id), stock: Number(v.stock), mrp: v.mrp === '' ? null : v.mrp })
    } catch (err) { setError(err.message) }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <ErrorBox>{error}</ErrorBox>
      <Field label="Product name"><input required minLength={2} value={v.name} onChange={set('name')} className={input} /></Field>
      <Field label="Category">
        <select value={v.category_id} onChange={set('category_id')} className={input}>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </Field>
      <div className="grid grid-cols-3 gap-3">
        <Field label="Price (₹)"><input required type="number" min="0.01" step="0.01" value={v.price} onChange={set('price')} className={input} /></Field>
        <Field label="MRP (₹)"><input type="number" min="0.01" step="0.01" value={v.mrp ?? ''} onChange={set('mrp')} className={input} /></Field>
        <Field label="Stock"><input required type="number" min="0" step="1" value={v.stock} onChange={set('stock')} className={input} /></Field>
      </div>
      <Field label="Image URL" hint="Optional. e.g. /products/maggi.svg"><input value={v.image_url} onChange={set('image_url')} className={input} /></Field>
      <Field label="Description"><textarea rows={2} value={v.description} onChange={set('description')} className={input} /></Field>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onCancel} className={btnGhost}>Cancel</button>
        <button className={btnPrimary}>{initial ? 'Save changes' : 'Add product'}</button>
      </div>
    </form>
  )
}
