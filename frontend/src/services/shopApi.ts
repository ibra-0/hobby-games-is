import { requestApi } from './api'
import type { Order } from '../types'

// crypto.randomUUID requires HTTPS. The phone demo can also run over a local LAN.
export function orderReference() {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6] & 15) | 64
  bytes[8] = (bytes[8] & 63) | 128
  return Array.from(bytes, (b, i) =>
    ([4, 6, 8, 10].includes(i) ? '-' : '') + b.toString(16).padStart(2, '0')).join('')
}

export function createOrder(accessToken: string, id: string, cart: Record<string, number>) {
  const items = Object.entries(cart).map(([product_id, quantity]) => ({ product_id, quantity }))
  return requestApi<Order>('/orders', { accessToken, method: 'POST', body: JSON.stringify({ id, items }) })
}

export function updateOrder(accessToken: string, id: string, action: 'pay' | 'cancel') {
  return requestApi<Order>('/orders/' + id + '/' + action, { accessToken, method: 'POST' })
}
