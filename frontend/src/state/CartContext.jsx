import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { addItem, cartCount, cartTotal, setQuantity } from '../lib/cart'

const KEY = 'kiranahub.cart'
const CartContext = createContext(null)

function load() {
  try { return JSON.parse(localStorage.getItem(KEY)) ?? [] } catch { return [] }
}

export function CartProvider({ children }) {
  const [items, setItems] = useState(load)
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(items)) } catch { /* ignore */ } }, [items])

  const value = useMemo(() => ({
    items,
    count: cartCount(items),
    total: cartTotal(items),
    add: (product, qty = 1) => setItems((cur) => addItem(cur, product, qty)),
    setQty: (id, qty) => setItems((cur) => setQuantity(cur, id, qty)),
    clear: () => setItems([]),
  }), [items])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export const useCart = () => useContext(CartContext)
