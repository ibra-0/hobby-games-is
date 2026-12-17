import { LayoutGrid, ShoppingCart, Package } from 'lucide-react'
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from 'react'
export const Button = ({className='',...p}:ButtonHTMLAttributes<HTMLButtonElement>) =>
  <button {...p} className={`hg-button hg-primary disabled:cursor-not-allowed ${className}`} />
export const Card = ({children}:{children:ReactNode}) => <div className="rounded-xl border border-gray-200 bg-white p-4">{children}</div>
export const Input = (p:InputHTMLAttributes<HTMLInputElement>) => <input {...p} className="w-full min-w-0 rounded-xl border border-gray-300 bg-white p-3" />
export const Nav = ({tabs,active,onSelect}:{tabs:string[];active:string;onSelect:(t:string)=>void}) =>
  <nav aria-label="Shop sections" className="flex gap-1 rounded-xl bg-gray-200 p-1">{tabs.map(t=>
    <button key={t} onClick={()=>onSelect(t)} aria-current={t.startsWith(active) ? 'page' : undefined}
      className={`hg-button flex-1 whitespace-nowrap !px-2 ${t.startsWith(active)?'bg-white shadow-sm':''}`}>
      {t.startsWith('Cart')?<ShoppingCart size={17}/>:t==='Orders'?<Package size={17}/>:<LayoutGrid size={17}/>}{t}
    </button>)}</nav>
