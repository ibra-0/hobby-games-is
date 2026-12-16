import { LayoutGrid, ShoppingCart, Package } from 'lucide-react'
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from 'react'
export const Button = ({className='',...p}:ButtonHTMLAttributes<HTMLButtonElement>) =>
  <button {...p} className={`rounded-xl bg-[#E63946] px-4 py-3 font-semibold text-white disabled:opacity-40 ${className}`} />
export const Card = ({children}:{children:ReactNode}) => <div className="rounded-xl border border-gray-200 bg-white p-4">{children}</div>
export const Input = (p:InputHTMLAttributes<HTMLInputElement>) => <input {...p} className="w-full min-w-0 rounded-xl border border-gray-300 bg-white p-3" />
export const Nav = ({tabs,active,onSelect}:{tabs:string[];active:string;onSelect:(t:string)=>void}) =>
  <nav className="fixed inset-x-0 bottom-0 flex bg-[#1D2533] p-2">{tabs.map(t=>
    <button key={t} onClick={()=>onSelect(t)} className={`flex-1 rounded-xl py-3 text-white ${t.startsWith(active)?'bg-[#E63946]':''}`}>{t.startsWith('Cart')?<ShoppingCart className="mx-auto"/>:t==='Orders'?<Package className="mx-auto"/>:<LayoutGrid className="mx-auto"/>}{t}</button>)}</nav>
