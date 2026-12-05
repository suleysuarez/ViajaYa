import network from './red-nacional.json'

export const routes = network.filter((_, i) => i % 2 === 0)
