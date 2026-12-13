import { describe, expect, it } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import ComparisonCard from './ComparisonCard'

const now = new Date().toISOString()
const price = (slug, name, value, extra = {}) => ({
  platform: { id: 1, slug, name }, listed_name: name, price: value, mrp: null, discount_percent: null,
  in_stock: true, delivery_minutes: 10, url: '', fetched_at: now, is_lowest: false, ...extra,
})

describe('ComparisonCard', () => {
  it('highlights the lowest price and shows savings, stock and freshness', () => {
    render(<ComparisonCard item={{
      id: 1, name: 'Amul Taaza Toned Milk 500ml', brand: 'Amul', size: '500ml', category: 'Dairy', image_url: '',
      lowest_price: '32.00', lowest_platform: 'Zepto', max_saving: '2.00',
      prices: [
        price('zepto', 'Zepto', '32.00', { is_lowest: true, mrp: '34.00', discount_percent: 6 }),
        price('blinkit', 'Blinkit', '34.00'),
        price('instamart', 'Swiggy Instamart', '30.00', { in_stock: false }),
      ],
    }} />)

    expect(screen.getByText(/Cheapest on/)).toHaveTextContent('Cheapest on Zepto at ₹32.00')
    expect(screen.getByText('save up to ₹2.00')).toBeInTheDocument()
    expect(within(screen.getByTestId('price-zepto')).getByText('Lowest')).toBeInTheDocument()
    expect(within(screen.getByTestId('price-zepto')).getByText('6% off')).toBeInTheDocument()
    expect(within(screen.getByTestId('price-blinkit')).queryByText('Lowest')).not.toBeInTheDocument()
    expect(within(screen.getByTestId('price-instamart')).getByText('Out of stock')).toBeInTheDocument()
    expect(within(screen.getByTestId('price-blinkit')).getByText(/updated just now/)).toBeInTheDocument()
  })
})
