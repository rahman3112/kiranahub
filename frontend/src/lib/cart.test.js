import { describe, expect, it } from 'vitest'
import { addItem, cartCount, cartTotal, groupByVendor, setQuantity } from './cart'

const product = (id, vendorId, price, stock = 5) => ({
  id, name: `P${id}`, price, image_url: '', stock, vendor: { id: vendorId, store_name: `Store ${vendorId}` },
})

describe('cart', () => {
  it('adds, merges and caps quantity at stock', () => {
    let items = addItem([], product(1, 1, '10.00', 3), 2)
    items = addItem(items, product(1, 1, '10.00', 3), 5)
    expect(items).toHaveLength(1)
    expect(items[0].quantity).toBe(3)
  })

  it('updates and removes lines', () => {
    let items = addItem([], product(1, 1, '10.00'))
    items = setQuantity(items, 1, 4)
    expect(items[0].quantity).toBe(4)
    expect(setQuantity(items, 1, 0)).toEqual([])
  })

  it('totals and groups lines per vendor like the backend split', () => {
    let items = addItem([], product(1, 1, '30.00'), 2)
    items = addItem(items, product(2, 2, '55.50'))
    items = addItem(items, product(3, 1, '5.00'))
    expect(cartTotal(items)).toBe(120.5)
    expect(cartCount(items)).toBe(4)
    const groups = groupByVendor(items)
    expect(groups.map((g) => [g.store_name, g.subtotal])).toEqual([['Store 1', 65], ['Store 2', 55.5]])
  })
})
