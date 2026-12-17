import { useEffect, useRef, useState } from 'react'
import { Clock3, UsersRound, ArrowLeft, MapPin } from 'lucide-react'
import { Button, Card, Input, Nav } from '../../components/ui'
import { formatMoney as money } from '../../services/api'
import { useApiResource } from '../../services/useApiResource'
import * as api from '../../services/shopApi'
import type { Order, Product } from '../../types'

const labels = { pending: 'Awaiting payment', paid: 'Paid', processing: 'Packing',
  ready: 'Ready for pickup', completed: 'Picked up', cancelled: 'Cancelled' }
const emptyFilters = { q: '', players: '', time: '', budget: '' }
type Profile = { reward: { status: string; percent: number } }
type Props = { accessToken: string; active: boolean; gameId: string; tab: 'Catalog' | 'Cart' | 'Orders' }

export default function Shop({ accessToken, active, gameId, tab }: Props) {
  const [cart, setCart] = useState<Record<string, number>>({})
  const [f, setF] = useState(emptyFilters)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const reference = useRef('')
  const catalog = useApiResource<Product[]>('/products', accessToken)
  const profile = useApiResource<Profile>('/crm/me', accessToken)
  const orders = useApiResource<Order[]>('/orders', accessToken)
  const games = catalog.resource.status === 'ready' ? catalog.resource.data : []
  const reward = profile.resource.status === 'ready' ? profile.resource.data.reward : null
  const discount = reward?.status === 'available' ? reward.percent : 0

  useEffect(() => {
    if (!active) return
    if (tab === 'Orders') orders.reload()
    else catalog.reload()
    if (tab === 'Cart') profile.reload()
    setError('')
    window.scrollTo(0, 0)
  }, [active, gameId, tab])

  const open = games.find(p => p.id === gameId)
  const count = Object.values(cart).reduce((a, b) => a + b, 0)
  const lines = games.filter(p => cart[p.id])
  const sum = lines.reduce((s, p) => s + p.price * cart[p.id], 0)
  const unavailable = lines.length !== Object.keys(cart).length || lines.some(p => cart[p.id] > p.stock_quantity)
  const shown = games.filter(p => p.name.toLowerCase().includes(f.q.trim().toLowerCase())
    && (!f.players || (+f.players >= p.min_players && +f.players <= p.max_players))
    && (!f.time || p.play_time_minutes <= +f.time) && (!f.budget || p.price <= +f.budget))

  function change(id: string, delta: number) {
    setError('')
    reference.current = ''
    setCart(previous => {
      const next = { ...previous, [id]: (previous[id] || 0) + delta }
      if (next[id] <= 0) delete next[id]
      return next
    })
  }

  function go(section: string) {
    if (busy) return
    window.location.hash = section === 'Orders' ? 'shop/orders' : section.startsWith('Cart') ? 'shop/cart' : 'shop'
  }

  async function checkout(action: 'pay' | 'cancel', pendingId?: string) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      if (!pendingId) {
        reference.current ||= api.orderReference()
        await api.createOrder(accessToken, reference.current, cart)
      }
      const id = pendingId || reference.current
      await api.updateOrder(accessToken, id, action)
      if (id === reference.current) {
        if (action === 'pay') setCart({})
        reference.current = ''
      }
      window.location.hash = 'shop/orders'
      window.scrollTo(0, 0)
    } catch (e) {
      setError((e as Error).message + ' Check Orders before changing your cart.')
    } finally {
      catalog.reload()
      orders.reload()
      profile.reload()
      setBusy(false)
    }
  }

  function game(p: Product) {
    const n = cart[p.id] || 0
    return <Card key={p.id}>
      <div className="flex flex-col h-full gap-3">
        <button className="cursor-pointer text-left group" onClick={() => { window.location.hash = 'shop/game/' + p.id }}>
          <span className="text-sm text-gray-500 capitalize">{p.category} · {p.difficulty}</span>
          <strong className="block text-xl tracking-tight group-hover:underline">{p.name}</strong>
          <span className="game-meta">
            <span><UsersRound size={15}/>{p.min_players}–{p.max_players} players</span>
            <span><Clock3 size={15}/>{p.play_time_minutes} min</span>
          </span>
        </button>
        {open?.id === p.id && <p className="capitalize">{p.mechanics.join(', ')}</p>}
        <div className="mt-auto flex items-center justify-between gap-2 flex-wrap">
          <div><b>{money(p.price)}</b><p className="hg-muted text-xs">{p.stock_quantity} in stock</p></div>
          <Button disabled={busy || n >= p.stock_quantity} onClick={() => change(p.id, 1)}>
            {!p.stock_quantity ? 'Sold out' : n ? 'Add another (' + n + ')' : 'Add to cart'}
          </Button>
        </div>
      </div>
    </Card>
  }

  return <section className="hg-feature space-y-5">
    <header className="flex flex-wrap justify-between items-center gap-4">
      <div><h1>{open ? open.name : tab === 'Catalog' ? 'Board games' : tab}</h1>
        <p className="hg-muted flex items-center gap-1 text-sm"><MapPin size={15}/> In-store pickup · Almaty</p></div>
      <Nav tabs={['Catalog', count ? 'Cart (' + count + ')' : 'Cart', 'Orders']} active={tab} onSelect={go}/>
    </header>
    {error && <p role="alert" className="hg-error">{error}</p>}
    {tab === 'Orders' ? <div className="max-w-2xl space-y-3">
      <button className="hg-button hg-secondary" onClick={orders.reload} disabled={busy}>Refresh</button>
      {orders.resource.status === 'error' && <p role="alert">{orders.resource.message}</p>}
      {orders.resource.status === 'loading' && <p role="status">Loading orders…</p>}
      {orders.resource.status === 'ready' && (!orders.resource.data.length ? <p>No orders yet.</p> :
        orders.resource.data.map(o => <Card key={o.id}>
          <div className="flex flex-wrap justify-between gap-2">
            <b>Order #{o.id.slice(-8).toUpperCase()}</b>
            <strong className="text-[#b32135]">{labels[o.status]}</strong>
          </div>
          <p className="hg-muted text-xs">{new Date(o.created_at).toLocaleString('en-GB', {timeZone:'Asia/Almaty'})}</p>
          <p className="my-3">{o.items.map(i => i.name + ' × ' + i.quantity).join(', ')}</p>
          {o.discount_amount > 0 && <p>Discount: −{money(o.discount_amount)}</p>}
          <b>{money(o.total_amount)}</b>
          {o.status === 'pending' && o.payment_status !== 'paid' && <div className="mt-3 flex gap-2">
            <Button disabled={busy} onClick={() => checkout('pay', o.id)}>Pay (test)</Button>
            <button className="hg-button hg-secondary" disabled={busy} onClick={() => checkout('cancel', o.id)}>Cancel order</button>
          </div>}
        </Card>))}
    </div> : catalog.resource.status === 'error' ?
      <p className="hg-error" role="alert">{catalog.resource.message} <button onClick={catalog.reload}>Retry</button></p>
    : catalog.resource.status === 'loading' ? <p role="status">Loading games…</p>
    : open ? <>
      <button className="hg-text-button flex gap-2 items-center" onClick={() => go('Catalog')}><ArrowLeft size={17}/> All games</button>
      <div className="max-w-lg">{game(open)}</div>
      <h2>You may also like</h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">{games.filter(x => x.id !== open.id && x.stock_quantity > 0)
        .sort((a, b) => Number(b.category === open.category) - Number(a.category === open.category)
          || Math.abs(a.price - open.price) - Math.abs(b.price - open.price)).slice(0, 3).map(game)}</div>
    </> : tab === 'Catalog' ? <>
      <div className="grid grid-cols-3 sm:grid-cols-[2fr_1fr_1fr_1fr] gap-2">
        <div className="col-span-3 sm:col-span-1">
          <Input type="search" placeholder="Search games" aria-label="Search games" value={f.q} onChange={e => setF({...f, q:e.target.value})}/>
        </div>
        {([['players','Players'], ['time','Max min'], ['budget','Budget ₸']] as const).map(([k, l]) =>
          <Input key={k} type="number" min="1" placeholder={l} aria-label={l} value={f[k]} onChange={e => setF({...f, [k]:e.target.value})}/>)}
      </div>
      {shown.length ? <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">{shown.map(game)}</div> :
        <p>No matches. <button className="hg-text-button" onClick={() => setF(emptyFilters)}>Clear filters</button></p>}
    </> : <div className="max-w-2xl space-y-3">
      {!count ? <p>Your cart is empty. Add a game from the catalog.</p> : <>
        {lines.map(p => <Card key={p.id}>
          <div className="flex items-center flex-wrap justify-between gap-2">
            <div><b>{p.name}</b><p>{money(p.price * cart[p.id])}</p></div>
            <div className="flex items-center gap-3">
              <Button disabled={busy} aria-label={'Remove one ' + p.name} onClick={() => change(p.id, -1)}>−</Button>
              {cart[p.id]}
              <Button disabled={busy || cart[p.id] >= p.stock_quantity} aria-label={'Add one ' + p.name} onClick={() => change(p.id, 1)}>+</Button>
            </div>
          </div>
        </Card>)}
        {unavailable && <p role="alert" className="hg-error">Availability changed. Reduce quantities or <button className="underline"
          onClick={() => {setCart({}); reference.current = ''}}>clear cart</button>.</p>}
        <Card>
          <p>Subtotal: {money(sum)}</p>
          {discount > 0 && <p>Loyalty discount ({discount}%): −{money(sum * discount / 100)}</p>}
          {profile.resource.status === 'error' && <p role="alert">{profile.resource.message} <button onClick={profile.reload}>Retry</button></p>}
          <p className="text-xl font-extrabold">{reward ? 'Estimated total: ' + money(sum * (100 - discount) / 100) : 'Checking discount…'}</p>
          <p className="my-2 text-sm hg-muted">Test mode. No real money is charged.</p>
          <Button className="w-full" disabled={busy || unavailable || !reward} onClick={() => checkout('pay')}>{busy ? 'Processing…' : 'Pay (test)'}</Button>
        </Card>
      </>}
    </div>}
  </section>
}
