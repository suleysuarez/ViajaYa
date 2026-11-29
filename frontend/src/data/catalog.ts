import network from './red-nacional.json'
export type Catalog = {
  Rutas: string[]
  Buses: string[]
  Conductores: string[]
}
export const initialCatalog: Catalog = {
  Rutas: network.map(lane => lane.origin + ' → ' + lane.destination),
  Buses: network.map(lane => lane.plate),
  Conductores: network.map(lane => lane.driver),
}
