import type { DescriptiveStatistics } from '../utils/adminIndicators'

export function IndicadoresBoxplot({
  stats,
  title,
}: {
  stats: DescriptiveStatistics
  title: string
}) {
  if (stats.muestra_insuficiente || stats.n < 5) {
    return <p>Muestra insuficiente para el diagrama de caja.</p>
  }

  const values = [
    stats.minimo,
    stats.p25,
    stats.mediana,
    stats.p75,
    stats.maximo,
  ]

  if (values.some(v => v == null)) return null

  const [min, q1, median, q3, max] = values.map(Number)

  const position = (value: number) =>
    max === min ? 250 : 40 + 420 * (value - min) / (max - min)

  return (
    <figure className="a1-boxplot">
      <figcaption>Diagrama de caja: {title}</figcaption>

      <svg
        viewBox="0 0 500 110"
        role="img"
        aria-label={`${title}: minimo ${min}, Q1 ${q1}, mediana ${median}, Q3 ${q3}, maximo ${max}`}
      >
        <line x1={position(min)} x2={position(max)}
          y1="45" y2="45" stroke="currentColor" strokeWidth="2" />

        {[min, max].map((value, index) => (
          <line key={index}
            x1={position(value)} x2={position(value)}
            y1="30" y2="60" stroke="currentColor" strokeWidth="2" />
        ))}

        <rect
          x={position(q1)}
          y="23"
          width={Math.max(1, position(q3) - position(q1))}
          height="44"
          fill="#dce8ef"
          stroke="#173b5b"
          strokeWidth="2"
        />

        <line
          x1={position(median)} x2={position(median)}
          y1="23" y2="67" stroke="#173b5b" strokeWidth="3"
        />

        <text x="40" y="95" fontSize="12" fill="currentColor">
          {min.toLocaleString('es-CO')}
        </text>

        <text x="460" y="95" textAnchor="end"
          fontSize="12" fill="currentColor">
          {max.toLocaleString('es-CO')}
        </text>
      </svg>

      <small>
        Bigotes: minimo y maximo. Caja: percentiles 25 y 75.
        Linea central: mediana.
      </small>
    </figure>
  )
}
