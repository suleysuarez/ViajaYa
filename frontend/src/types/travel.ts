export type Role = 'cliente' | 'admin'
export type Member = { name: string; role: Role; email?: string }
export type Trip = {
  id: string
  origin: string
  destination: string
  departure: number
  arrival: number
  price: number
  bus: string
  driver: string
  dispatch?: 'En curso' | 'Finalizado'
  available?: number
  capacity: number
  busImageUrl?: string
  busImagePublicId?: string
  cancelled?: boolean
}
export type Seat = {
  id?: number
  number: number
  category?: string
  premium: boolean
  surcharge: number
  state: 'Libre' | 'Reservada' | 'Ocupada'
}
export type Passenger = {
  name: string
  document: string
  seat: number
  price: number
}
export type Purchase = {
  id: string
  trip: Trip
  passengers: Passenger[]
  expires: number
  state: 'Pendiente' | 'Pagada' | 'Expirada' | 'Abandonada'
  cancelled: number[]
  cancellations?: {time: number; amount: number}[]
  refunds: number
  paidAt?: number
}
export type Search = { origin: string; destination: string; date: string }
export type Payment = {
  purchase: string
  method: string
  result: 'Aprobado' | 'Pendiente' | 'Rechazado'
  time: number
}
