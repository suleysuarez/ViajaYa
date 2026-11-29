import type { Purchase, Trip, Seat, Payment } from '../types/travel'
import { day } from '../utils/format'
import network from './red-nacional.json'

export const routes = network.filter((_, i) => i % 2 === 0)
export const premiumSurcharge = 6000

export function sampleTrips(): Trip[] {
  return Array.from({length: 15}, (_, offset) => {
    const date = day(Date.now() + offset * 86400000)
    return network.map((lane) => {
      const departure = Date.parse(date + 'T' + String(lane.hour).padStart(2, '0') + ':00:00-05:00')
      return {
        id: date + '-' + lane.plate, origin: lane.origin, destination: lane.destination,
        departure, arrival: departure + lane.minutes * 60000, price: lane.price,
        bus: lane.plate, driver: lane.driver, capacity: 16,
      }
    })
  }).flat()
}

export function seatsFor(
  trip: Trip,
  orders: Purchase[],
  now = Date.now(),
): Seat[] {
  return Array.from({ length: trip.capacity }, (_, i) => {
    const number = i + 1
    const order = orders.find(
      (o) =>
        o.trip.id === trip.id &&
        !o.cancelled.includes(number) &&
        o.passengers.some((p) => p.seat === number) &&
        (o.state === 'Pagada' || (o.state === 'Pendiente' && o.expires > now)),
    )
    return {
      number,
      premium: i < 4,
      surcharge: i < 4 ? premiumSurcharge : 0,
      state: order
        ? order.state === 'Pagada'
          ? 'Ocupada'
          : 'Reservada'
        : 'Libre',
    }
  })
}
export function refundRate(departure: number, now = Date.now()) {
  const hours = (departure - now) / 3600000
  return hours > 24 ? 0.9 : hours >= 2 ? 0.5 : 0
}
export type Simulation = {
  trips: Trip[]
  orders: Purchase[]
  payments: Payment[]
}
