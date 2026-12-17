export interface Product {
  id: string
  name: string
  category: string
  price: number
  min_players: number
  max_players: number
  play_time_minutes: number
  stock_quantity: number
  difficulty: 'easy' | 'medium' | 'hard'
  mechanics: string[]
}
export type Status = 'pending' | 'paid' | 'processing' | 'ready' | 'completed' | 'cancelled'
export interface Order {
  id: string
  items: { product_id: string; name: string; quantity: number; unit_price: number }[]
  total_amount: number
  discount_amount: number
  status: Status
  payment_status: 'pending' | 'paid' | 'failed'
  created_at: string
}
