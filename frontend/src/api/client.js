const BASE_URL = import.meta.env.VITE_API_URL ?? ''
let token = null
let onUnauthorized = null

export const setToken = (value) => { token = value }
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn }

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status }
}

function messageFrom(body, status) {
  const detail = body?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map(({ loc = [], msg }) => {
      const field = loc.filter((p) => p !== 'body' && p !== 'query').join('.')
      return field ? `${field}: ${msg}` : msg
    }).join('; ')
  }
  return `Request failed (${status})`
}

async function request(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`
  let res
  try {
    res = await fetch(`${BASE_URL}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
  } catch {
    throw new ApiError('Cannot reach the server. Is the backend running?', 0)
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (res.status === 401 && token && onUnauthorized) onUnauthorized()
  if (!res.ok) throw new ApiError(messageFrom(data, res.status), res.status)
  return data
}

export function qs(params = {}) {
  const s = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '' && v !== false) s.append(k, v) })
  const text = s.toString()
  return text ? `?${text}` : ''
}

const get = (p) => request(p)
const post = (p, body) => request(p, { method: 'POST', body })
const put = (p, body) => request(p, { method: 'PUT', body })
const patch = (p, body) => request(p, { method: 'PATCH', body })
const del = (p) => request(p, { method: 'DELETE' })

export const api = {
  login: (b) => post('/api/auth/login', b),
  register: (b) => post('/api/auth/register', b),
  registerVendor: (b) => post('/api/auth/register-vendor', b),
  me: () => get('/api/auth/me'),

  compare: (f) => get(`/api/compare${qs(f)}`),
  platforms: () => get('/api/compare/platforms'),
  compareCategories: () => get('/api/compare/categories'),

  categories: () => get('/api/categories'),
  products: (f) => get(`/api/products${qs(f)}`),
  product: (id) => get(`/api/products/${id}`),

  checkout: (b) => post('/api/orders', b),
  myOrders: () => get('/api/orders/me'),

  vendorProducts: () => get('/api/vendor/products'),
  addProduct: (b) => post('/api/vendor/products', b),
  editProduct: (id, b) => put(`/api/vendor/products/${id}`, b),
  deleteProduct: (id) => del(`/api/vendor/products/${id}`),
  vendorOrders: () => get('/api/vendor/orders'),
  setOrderStatus: (id, status) => patch(`/api/vendor/orders/${id}`, { status }),
  vendorEarnings: () => get('/api/vendor/earnings'),

  adminVendors: () => get('/api/admin/vendors'),
  decideVendor: (id, status) => patch(`/api/admin/vendors/${id}`, { status }),
  addCategory: (name) => post('/api/admin/categories', { name }),
  deleteCategory: (id) => del(`/api/admin/categories/${id}`),
  adminProducts: () => get('/api/admin/products'),
  adminEditProduct: (id, b) => put(`/api/admin/products/${id}`, b),
  adminDeleteProduct: (id) => del(`/api/admin/products/${id}`),
  adminOrders: () => get('/api/admin/orders'),
  settlements: () => get('/api/admin/settlements'),
  settle: (vendorId) => post(`/api/admin/settlements/${vendorId}`),
  refreshPrices: () => post('/api/admin/prices/refresh'),
}
