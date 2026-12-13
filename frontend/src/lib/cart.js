/** Pure cart helpers (state lives in CartContext). */
export function addItem(items, product, qty = 1) {
  const existing = items.find((i) => i.product_id === product.id)
  const max = product.stock
  if (existing) {
    return items.map((i) => (i.product_id === product.id ? { ...i, quantity: Math.min(i.quantity + qty, max) } : i))
  }
  return [...items, {
    product_id: product.id, name: product.name, price: product.price, image_url: product.image_url,
    vendor_id: product.vendor.id, store_name: product.vendor.store_name, stock: max, quantity: Math.min(qty, max),
  }]
}

export const setQuantity = (items, productId, qty) =>
  qty <= 0 ? items.filter((i) => i.product_id !== productId)
    : items.map((i) => (i.product_id === productId ? { ...i, quantity: Math.min(qty, i.stock) } : i))

export const cartTotal = (items) => items.reduce((sum, i) => sum + Number(i.price) * i.quantity, 0)
export const cartCount = (items) => items.reduce((sum, i) => sum + i.quantity, 0)

/** Groups lines by vendor, mirroring how the backend splits the order. */
export function groupByVendor(items) {
  const groups = new Map()
  items.forEach((i) => {
    if (!groups.has(i.vendor_id)) groups.set(i.vendor_id, { vendor_id: i.vendor_id, store_name: i.store_name, items: [] })
    groups.get(i.vendor_id).items.push(i)
  })
  return [...groups.values()].map((g) => ({ ...g, subtotal: cartTotal(g.items) }))
}
