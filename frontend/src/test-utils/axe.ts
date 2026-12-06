/* =============================================================================
   Auditoría de accesibilidad automática (axe-core) para las pruebas de pantallas.
   Revisa WCAG 2.0/2.1 A y AA más buenas prácticas.
   Quedan fuera tres tipos de regla que no se pueden evaluar en jsdom:
     · color-contrast: jsdom no calcula estilos reales (el contraste se revisa en
       el navegador con axe o Lighthouse);
     · reglas de página completa (landmark-one-main, page-has-heading-one,
       region): las pantallas se prueban sueltas, sin el encabezado de la app;
     · no-autoplay-audio: exige descargar el video (ver más abajo).
   ============================================================================= */

import axe from 'axe-core'

// jsdom no implementa <canvas>: axe lo consulta para detectar iconos hechos con
// fuentes y jsdom imprime «Not implemented» en consola. Se responde «sin contexto».
if (typeof HTMLCanvasElement !== 'undefined') {
  HTMLCanvasElement.prototype.getContext = (() => null) as typeof HTMLCanvasElement.prototype.getContext
}

export async function accessibilityViolations(container: Element = document.body) {
  const results = await axe.run(container, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] },
    rules: {
      'color-contrast': { enabled: false },
      'landmark-one-main': { enabled: false },
      'page-has-heading-one': { enabled: false },
      // Necesita descargar el video para medirlo, algo que jsdom no puede hacer
      // (axe espera 20 s y se rinde). Los videos del proyecto van siempre silenciados.
      'no-autoplay-audio': { enabled: false },
      region: { enabled: false },
    },
  })

  return results.violations
}

/** Texto legible con las violaciones, para que el fallo de la prueba diga qué corregir. */
export function describeViolations(
  violations: Awaited<ReturnType<typeof accessibilityViolations>>,
) {
  return violations
    .map(
      (v) =>
        `${v.id} (${v.impact}): ${v.help}\n` +
        v.nodes.map((n) => `   ${n.target.join(' ')} → ${n.html.slice(0, 100)}`).join('\n'),
    )
    .join('\n')
}
