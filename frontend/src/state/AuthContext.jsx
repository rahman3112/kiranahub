import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, setToken, setUnauthorizedHandler } from '../api/client'

const KEY = 'kiranahub.session'
const AuthContext = createContext(null)

function load() {
  try {
    const s = JSON.parse(localStorage.getItem(KEY))
    if (s?.token) { setToken(s.token); return s }
  } catch { /* treat as signed out */ }
  return null
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(load)

  const save = useCallback(({ access_token: token, user }) => {
    const next = { token, user }
    setToken(token)
    localStorage.setItem(KEY, JSON.stringify(next))
    setSession(next)
    return user
  }, [])

  const logout = useCallback(() => {
    setToken(null)
    localStorage.removeItem(KEY)
    setSession(null)
  }, [])

  const refreshUser = useCallback(async () => {
    const user = await api.me()
    setSession((s) => {
      const next = { ...s, user }
      localStorage.setItem(KEY, JSON.stringify(next))
      return next
    })
  }, [])

  useEffect(() => { setUnauthorizedHandler(logout); return () => setUnauthorizedHandler(null) }, [logout])

  const value = useMemo(() => ({
    user: session?.user ?? null,
    login: async (email, password) => save(await api.login({ email, password })),
    register: async (data) => save(await api.register(data)),
    registerVendor: async (data) => save(await api.registerVendor(data)),
    logout,
    refreshUser,
  }), [session, save, logout, refreshUser])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
