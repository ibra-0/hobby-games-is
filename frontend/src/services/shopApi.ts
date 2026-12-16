// Mock backend. Replace these function bodies with fetch() calls once the team API is merged.
import { products } from '../mocks/products'
import type { Order, Product } from '../types'
type Db = { stock:Record<string,number>; orders:Order[] }
const load = ():Db => { try { return JSON.parse(localStorage.getItem('hg2')!) || {stock:{},orders:[]} } catch { return {stock:{},orders:[]} } }
const save = (db:Db) => localStorage.setItem('hg2', JSON.stringify(db))
export const getProducts = ():Product[] => { const {stock} = load(); return products.map(p=>({...p, stock_quantity: stock[p.id] ?? p.stock_quantity})) }
export const getOrders = () => load().orders
// Team rule: regular (2-4 paid orders) 5%, vip (5+) 10%
export const getDiscount = () => { const n = load().orders.filter(o=>o.payment_status==='paid').length; return n>=5 ? 0.1 : n>=2 ? 0.05 : 0 }
// Stand-in for Ibrakhim's recommender: same category first, then closest price
export const getSimilar = (p:Product) => getProducts().filter(x=>x.id!==p.id && x.stock_quantity>0)
  .sort((a,b)=>Number(b.category===p.category)-Number(a.category===p.category) || Math.abs(a.price-p.price)-Math.abs(b.price-p.price)).slice(0,3)
export function pay(cart:Record<string,number>):Order {
  const db = load(), list = getProducts(); let sum = 0
  const items = Object.entries(cart).map(([id,quantity])=>{
    const p = list.find(x=>x.id===id)!
    if (quantity > p.stock_quantity) throw new Error(`Only ${p.stock_quantity} of ${p.name} left. Reduce the quantity.`)
    db.stock[p.id] = p.stock_quantity - quantity; sum += p.price*quantity
    return {product_id:p.id, quantity, unit_price:p.price}
  })
  const discount_amount = Math.round(sum*getDiscount())
  const order:Order = {id:crypto.randomUUID?.() ?? String(Date.now()), items, total_amount:sum-discount_amount, discount_amount, status:'paid', payment_status:'paid', created_at:new Date().toISOString()}
  db.orders.push(order); save(db); return order
}
// Demo only: in the real system staff change the status
export function advance(id:string) {
  const db = load(), flow = ['paid','processing','ready','completed'] as const
  const o = db.orders.find(x=>x.id===id)!; o.status = flow[Math.min(flow.indexOf(o.status as typeof flow[number])+1,3)]; save(db)
}
