import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, qs, setToken } from './client'

afterEach(() => { vi.unstubAllGlobals(); setToken(null) })

const mockFetch = (status, body) => {
  const fn = vi.fn().mockResolvedValue({ ok: status < 400, status, json: () => Promise.resolve(body) })
  vi.stubGlobal('fetch', fn)
  return fn
}

describe('api client', () => {
  it('builds query strings without empty filters', () => {
    expect(qs({ q: 'milk', category: '', in_stock_only: false, max_price: 50 })).toBe('?q=milk&max_price=50')
  })
  it('sends the token and JSON body', async () => {
    const fetchMock = mockFetch(201, {})
    setToken('t1')
    await api.checkout({ items: [] })
    const [url, opts] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/orders')
    expect(opts.headers.Authorization).toBe('Bearer t1')
  })
  it('turns server errors into readable messages', async () => {
    mockFetch(400, { detail: "Only 1 left of 'Milk'" })
    await expect(api.checkout({})).rejects.toThrow("Only 1 left of 'Milk'")
    mockFetch(422, { detail: [{ loc: ['body', 'price'], msg: 'must be greater than 0' }] })
    await expect(api.addProduct({})).rejects.toThrow('price: must be greater than 0')
  })
})
