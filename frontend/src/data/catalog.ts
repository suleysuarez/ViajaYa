import { routes } from './demo'
export type Catalog = {
  Rutas: string[]
  Buses: string[]
  Conductores: string[]
}
export const initialCatalog: Catalog = {
  Rutas: routes.flatMap((r) => [
    r.origin + ' → ' + r.destination,
    r.destination + ' → ' + r.origin,
  ]),
  Buses: ['VYA-100', 'VYA-101', 'VYA-102'],
  Conductores: ['Lina Díaz', 'Carlos Vera', 'Luis Rojas'],
}
