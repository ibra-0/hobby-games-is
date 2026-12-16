import { useState } from 'react'
import { Button, Card, Input, Nav } from '../../components/ui'
import * as api from '../../services/shopApi'
import type { Product } from '../../types'
const tg = (n:number) => `${n.toLocaleString('en-US')} ₸`
const labels = {pending:'Pending',paid:'Paid',processing:'Processing',ready:'Ready for pickup',completed:'Completed',cancelled:'Cancelled'}
export default function Shop() {
  const [tab,setTab] = useState('Catalog')
  const [open,setOpen] = useState<Product|null>(null)
  const [cart,setCart] = useState<Record<string,number>>({})
  const [f,setF] = useState({q:'',players:'',time:'',budget:''})
  const [error,setError] = useState('')
  const [,setTick] = useState(0)
  const all = api.getProducts(), discount = api.getDiscount()
  const count = Object.values(cart).reduce((a,b)=>a+b,0)
  const byId = (id:string) => all.find(p=>p.id===id)!
  const sum = Object.entries(cart).reduce((s,[id,n])=>s+byId(id).price*n,0)
  const shown = all.filter(p=>p.name.toLowerCase().includes(f.q.toLowerCase())
    && (!f.players || (+f.players>=p.min_players && +f.players<=p.max_players))
    && (!f.time || p.play_time_minutes<=+f.time) && (!f.budget || p.price<=+f.budget))
  const change = (id:string,d:number) => { setError(''); setCart(c=>{
    const n = Math.min((c[id]||0)+d, byId(id).stock_quantity), next = {...c,[id]:n}
    if (n<=0) delete next[id]
    return next }) }
  const go = (t:string) => { setOpen(null); setError(''); setTab(t.split(' ')[0]) }
  const pay = () => { if (!count) return
    try { api.pay(cart); setCart({}); setTab('Orders') } catch(e) { setError((e as Error).message) } }
  const row = (p:Product) => <Card key={p.id}>
    <button className="w-full text-left" onClick={()=>{setOpen(p);scrollTo(0,0)}}>
      <b>{p.name}</b><p className="text-sm text-gray-500">{p.category}, {p.min_players}–{p.max_players} players, {p.play_time_minutes} min</p></button>
    <div className="mt-2 flex items-center justify-between"><b>{tg(p.price)}</b>
      <Button disabled={(cart[p.id]||0)>=p.stock_quantity} onClick={()=>change(p.id,1)}>{p.stock_quantity?'Add to cart':'Sold out'}</Button></div></Card>
  return <main className="mx-auto max-w-md space-y-3 p-4 pb-28">
    <h1 className="text-2xl font-extrabold">Hobby Games Kazakhstan</h1>
    {open ? <>
      <button className="py-2 text-[#E63946]" onClick={()=>setOpen(null)}>Back</button>
      {row(byId(open.id))}<p>Age {open.min_age}+. In stock: {byId(open.id).stock_quantity}. Difficulty: {open.difficulty}</p>
      <h2 className="font-semibold">You may also like</h2>{api.getSimilar(open).map(row)}
    </> : tab==='Catalog' ? <>
      <Input placeholder="Search games" value={f.q} onChange={e=>setF({...f,q:e.target.value})}/>
      <div className="flex gap-2">{([['players','Players'],['time','Max min'],['budget','Budget ₸']] as const).map(([k,l])=>
        <Input key={k} type="number" min="1" placeholder={l} aria-label={l} value={f[k]} onChange={e=>setF({...f,[k]:e.target.value})}/>)}</div>
      {shown.length ? shown.map(row) : <p>No games match. Clear a filter to see more.</p>}
    </> : tab==='Cart' ? <>
      {!count && <p>Your cart is empty. Add a game from the catalog.</p>}
      {Object.entries(cart).map(([id,n])=><Card key={id}><b>{byId(id).name}</b>
        <div className="mt-2 flex items-center gap-4"><Button onClick={()=>change(id,-1)}>−</Button>{n}<Button onClick={()=>change(id,1)}>+</Button></div></Card>)}
      {count>0 && <Card><p>Subtotal: {tg(sum)}</p><p>Discount: {discount*100}%</p>
        <p className="text-xl font-extrabold">Total: {tg(Math.round(sum*(1-discount)))}</p>
        <p className="my-2 text-sm text-gray-500">Test mode. No real money is charged.</p>
        <Button className="w-full" onClick={pay}>Pay (test)</Button></Card>}
      {error && <p role="alert" className="text-[#E63946]">{error}</p>}
    </> : <>
      {!api.getOrders().length && <p>No orders yet.</p>}
      {[...api.getOrders()].reverse().map(o=><Card key={o.id}><b>Order #{o.id.slice(-6)}, {tg(o.total_amount)}</b>
        <p>{o.items.map(i=>`${byId(i.product_id).name} × ${i.quantity}`).join(', ')}</p>
        <p className="my-2 font-semibold text-[#E63946]">{labels[o.status]}</p>
        {o.status!=='completed' && <Button onClick={()=>{api.advance(o.id);setTick(t=>t+1)}}>Demo: next status</Button>}</Card>)}
    </>}
    <Nav tabs={['Catalog',count?`Cart (${count})`:'Cart','Orders']} active={tab} onSelect={go}/>
  </main>
}
