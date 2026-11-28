import type { Purchase, Trip, Seat, Payment } from '../types/travel'
import { day } from '../utils/format'
export const routes = [
  { origin: 'Pamplona', destination: 'Cúcuta', minutes: 150, price: 32000 },
  {
    origin: 'Bucaramanga',
    destination: 'Pamplona',
    minutes: 270,
    price: 68000,
  },
  { origin: 'Cúcuta', destination: 'Ocaña', minutes: 300, price: 62000 },
]
export function sampleTrips(): Trip[] {
  return Array.from({ length: 15 }, (_, offset) =>
    routes.flatMap((r, index) =>
      [false, true].map((reverse) => {
        const date = day(Date.now() + offset * 86400000)
        const departure = Date.parse(
          date + 'T' + (reverse ? '16' : '07') + ':30:00-05:00',
        )
        return {
          id: [date, index, Number(reverse)].join('-'),
          origin: reverse ? r.destination : r.origin,
          destination: reverse ? r.origin : r.destination,
          departure,
          arrival: departure + r.minutes * 60000,
          price: r.price,
          bus: 'VYA-10' + index,
          driver: ['Lina Díaz', 'Carlos Vera', 'Luis Rojas'][index],
          capacity: 16,
        }
      }),
    ),
  ).flat()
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
      surcharge: i < 4 ? 6000 : 0,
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
