import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ErrorBox, Field, btnPrimary, input } from '../components/ui'
import { useAuth } from '../state/AuthContext'

const HOME = { customer: '/shop', vendor: '/vendor', admin: '/admin' }

export default function AuthPage({ mode }) {
  const isRegister = mode === 'register'
  const auth = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [asVendor, setAsVendor] = useState(false)
  const [form, setForm] = useState({ name: '', email: '', password: '', store_name: '', description: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      let user
      if (!isRegister) user = await auth.login(form.email, form.password)
      else if (asVendor) user = await auth.registerVendor(form)
      else user = await auth.register({ name: form.name, email: form.email, password: form.password })
      navigate(location.state?.from ?? HOME[user.role] ?? '/')
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <div className="rounded-3xl bg-white p-8 shadow-sm ring-1 ring-slate-200">
        <h1 className="text-2xl font-bold text-slate-900">{isRegister ? 'Create your account' : 'Welcome back'}</h1>
        <p className="mt-1 text-sm text-slate-500">{isRegister ? 'Shop from local stores, or sell your own products.' : 'Log in as a customer, vendor or admin.'}</p>
        {isRegister && (
          <div className="mt-6 grid grid-cols-2 gap-1 rounded-xl bg-slate-100 p-1 text-sm font-medium">
            <button type="button" onClick={() => setAsVendor(false)} className={`rounded-lg py-2 ${!asVendor ? 'bg-white shadow-sm' : 'text-slate-500'}`}>I want to shop</button>
            <button type="button" onClick={() => setAsVendor(true)} className={`rounded-lg py-2 ${asVendor ? 'bg-white shadow-sm' : 'text-slate-500'}`}>I want to sell</button>
          </div>
        )}
        <form onSubmit={submit} className="mt-6 space-y-4">
          <ErrorBox>{error}</ErrorBox>
          {isRegister && <Field label="Full name"><input required value={form.name} onChange={set('name')} className={input} /></Field>}
          <Field label="Email"><input required type="email" value={form.email} onChange={set('email')} className={input} /></Field>
          <Field label="Password"><input required type="password" minLength={6} value={form.password} onChange={set('password')} className={input} /></Field>
          {isRegister && asVendor && (
            <>
              <Field label="Store name"><input required minLength={2} value={form.store_name} onChange={set('store_name')} className={input} /></Field>
              <Field label="About your store" hint="An admin reviews new stores before they can sell.">
                <textarea rows={2} value={form.description} onChange={set('description')} className={input} />
              </Field>
            </>
          )}
          <button disabled={busy} className={`${btnPrimary} w-full py-2.5`}>{busy ? 'Please wait…' : isRegister ? (asVendor ? 'Register store' : 'Create account') : 'Log in'}</button>
        </form>
        <p className="mt-6 text-center text-sm text-slate-500">
          {isRegister ? 'Already have an account? ' : 'New here? '}
          <Link to={isRegister ? '/login' : '/register'} className="font-semibold text-emerald-700 hover:underline">{isRegister ? 'Log in' : 'Create an account'}</Link>
        </p>
      </div>
      {!isRegister && (
        <div className="mt-4 rounded-2xl bg-white/70 p-4 text-xs text-slate-500 ring-1 ring-slate-200">
          <p className="mb-1 font-semibold text-slate-700">Demo accounts (after running the seed script)</p>
          <p>Customer: customer@kiranahub.dev / customer123</p>
          <p>Vendor: ravi@freshmart.dev / vendor123</p>
          <p>Admin: admin@kiranahub.dev / admin123</p>
        </div>
      )}
    </div>
  )
}
