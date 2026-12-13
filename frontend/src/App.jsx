import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import AdminPage from './pages/AdminPage'
import AuthPage from './pages/AuthPage'
import CartPage from './pages/CartPage'
import ComparePage from './pages/ComparePage'
import OrdersPage from './pages/OrdersPage'
import ProductPage from './pages/ProductPage'
import ShopPage from './pages/ShopPage'
import VendorPage from './pages/VendorPage'
import { AuthProvider, useAuth } from './state/AuthContext'
import { CartProvider } from './state/CartContext'

function RequireRole({ role, children }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== role) return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<ComparePage />} />
            <Route path="shop" element={<ShopPage />} />
            <Route path="product/:id" element={<ProductPage />} />
            <Route path="cart" element={<CartPage />} />
            <Route path="login" element={<AuthPage mode="login" />} />
            <Route path="register" element={<AuthPage mode="register" />} />
            <Route path="orders" element={<RequireRole role="customer"><OrdersPage /></RequireRole>} />
            <Route path="vendor" element={<RequireRole role="vendor"><VendorPage /></RequireRole>} />
            <Route path="admin" element={<RequireRole role="admin"><AdminPage /></RequireRole>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </CartProvider>
    </AuthProvider>
  )
}
