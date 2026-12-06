const municipalities = new Set([
  'abrego', 'arboledas', 'bochalema', 'bucarasica',
  'cacota', 'cachira', 'chinacota', 'chitaga',
  'convencion', 'cucuta', 'cucutilla', 'durania',
  'el carmen', 'el tarra', 'el zulia', 'gramalote',
  'hacari', 'herran', 'labateca', 'la esperanza',
  'la playa', 'los patios', 'lourdes', 'mutiscua',
  'ocana', 'pamplona', 'pamplonita', 'puerto santander',
  'ragonvalia', 'salazar', 'salazar de las palmas',
  'san calixto', 'san cayetano', 'santiago',
  'sardinata', 'silos', 'teorama', 'tibu',
  'toledo', 'villa caro', 'villa del rosario',
])

export function normalizeCity(value: string) {
  const city = value.normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase()

  if (city === 'mustiscua') return 'mutiscua'
  if (city === 'san jose de cucuta') return 'cucuta'
  return city
}

export function isRegionalRoute(origin: string, destination: string) {
  return municipalities.has(normalizeCity(origin)) &&
    municipalities.has(normalizeCity(destination))
}

export function displayCity(value: string) {
  const names: Record<string, string> = {
    cucuta: 'C\u00facuta',
    ocana: 'Oca\u00f1a',
    chinacota: 'Chin\u00e1cota',
    mutiscua: 'Mutiscua',
  }

  return names[normalizeCity(value)] ?? value.trim()
}


export const regionalCities = [
  '\u00c1brego',
  'Arboledas',
  'Bochalema',
  'Bucarasica',
  'C\u00e1chira',
  'C\u00e1cota',
  'Chin\u00e1cota',
  'Chitag\u00e1',
  'Convenci\u00f3n',
  'C\u00facuta',
  'Cucutilla',
  'Durania',
  'El Carmen',
  'El Tarra',
  'El Zulia',
  'Gramalote',
  'Hacar\u00ed',
  'Herr\u00e1n',
  'Labateca',
  'La Esperanza',
  'La Playa',
  'Los Patios',
  'Lourdes',
  'Mutiscua',
  'Oca\u00f1a',
  'Pamplona',
  'Pamplonita',
  'Puerto Santander',
  'Ragonvalia',
  'Salazar',
  'San Calixto',
  'San Cayetano',
  'Santiago',
  'Sardinata',
  'Silos',
  'Teorama',
  'Tib\u00fa',
  'Toledo',
  'Villa Caro',
  'Villa del Rosario',
].sort((a, b) => a.localeCompare(b, 'es'))
