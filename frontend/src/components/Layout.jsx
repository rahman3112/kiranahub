import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../state/AuthContext'
import { useCart } from '../state/CartContext'

const link = ({ isActive }) => `rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-emerald-50 text-emerald-700' : 'text-slate-600 hover:text-slate-900'}`

export default function Layout() {
  const { user, logout } = useAuth()
  const { count } = useCart()
  const role = user?.role
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/85 backdrop-blur">
        <nav className="mx-auto flex max-w-7xl flex-wrap items-center gap-2 px-4 py-3 sm:px-6">
          <Link to="/" className="mr-2 flex items-center gap-2 text-lg font-extrabold tracking-tight text-emerald-700">
            <img src="/favicon.svg" alt="" className="h-7 w-7" /> KiranaHub
          </Link>
          <div className="order-3 flex w-full gap-1 overflow-x-auto sm:order-none sm:w-auto">
            <NavLink to="/" end className={link}>Compare prices</NavLink>
            <NavLink to="/shop" className={link}>Shop</NavLink>
            {role === 'customer' && <NavLink to="/orders" className={link}>My orders</NavLink>}
            {role === 'vendor' && <NavLink to="/vendor" className={link}>Vendor dashboard</NavLink>}
            {role === 'admin' && <NavLink to="/admin" className={link}>Admin</NavLink>}
          </div>
          <div className="ml-auto flex items-center gap-2">
            {role !== 'vendor' && role !== 'admin' && (
              <NavLink to="/cart" className="relative rounded-lg px-3 py-2 text-sm font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50">
                Cart
                {count > 0 && <span className="absolute -right-2 -top-2 rounded-full bg-emerald-600 px-1.5 text-xs font-bold text-white" aria-label={`${count} items in cart`}>{count}</span>}
              </NavLink>
            )}
            {user ? (
              <>
                <span className="hidden text-right text-sm sm:block">
                  <span className="block font-medium text-slate-900">{user.name}</span>
                  <span className="block text-xs capitalize text-emerald-700">{user.role}</span>
                </span>
                <button onClick={logout} className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50">Log out</button>
              </>
            ) : (
              <Link to="/login" className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-500">Log in</Link>
            )}
          </div>
        </nav>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6"><Outlet /></main>
      <footer className="border-t border-slate-200 py-6 text-center text-xs text-slate-400">
        Demo prices come from a sample feed; see README for how live data is collected.
      </footer>
    </div>
  )
}
