export type FormValues = Record<string, FormDataEntryValue>
export type FieldErrors = Record<string, string>

export function validateAdminForm(data: FormValues): FieldErrors {
  const errors: FieldErrors = {}

  const value = (key: string) => String(data[key] ?? '').trim()
  const has = (key: string) => key in data

  const text = (key: string, label: string, max: number) => {
    if (!has(key)) return

    if (!value(key)) {
      errors[key] = `${label} es obligatorio.`
    } else if (value(key).length > max) {
      errors[key] = `${label}: maximo ${max} caracteres.`
    }
  }

  const number = (
    key: string,
    label: string,
    min: number,
    max: number,
    integer = false,
  ) => {
    if (!has(key)) return

    const n = Number(value(key))

    if (
      !value(key) ||
      !Number.isFinite(n) ||
      n < min ||
      n > max ||
      (integer && !Number.isInteger(n))
    ) {
      errors[key] = `${label}: ingresa un valor ${integer ? 'entero ' : ''}entre ${min} y ${max}.`
    }
  }

  text('origen', 'Origen', 50)
  text('destino', 'Destino', 50)
  text('modelo', 'Modelo', 30)
  text('nombre', 'Nombre', 100)
  text('documento', 'Documento', 15)
  text('licencia', 'Licencia', 20)

  const normalize = (s: string) =>
    s.normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/\s+/g, ' ')
      .toLowerCase()

  if (
    value('origen') &&
    value('destino') &&
    normalize(value('origen')) === normalize(value('destino'))
  ) {
    errors.destino = 'El destino debe ser diferente del origen.'
  }

  if (has('placa') && !/^[A-Z0-9]{6}$/.test(value('placa'))) {
    errors.placa = 'La placa debe tener 6 letras mayusculas o numeros.'
  }

  number('capacidad', 'Capacidad', 1, 255, true)
  number('distancia_km', 'Distancia', 1, 32767, true)
  number('duracion_estimada_min', 'Duracion', 1, 32767, true)

  for (const key of ['id_ruta', 'id_bus', 'id_conductor']) {
    if (has(key) && (
      !value(key) ||
      !Number.isSafeInteger(Number(value(key))) ||
      Number(value(key)) <= 0
    )) {
      errors[key] = 'Selecciona una opcion valida.'
    }
  }

  for (const key of ['precio_base', 'precio', 'recargo']) {
    if (!has(key)) continue

    const min = key === 'precio' || key === 'precio_base' ? 0.01 : 0
    const n = Number(value(key))

    if (
      !/^\d+(\.\d{1,2})?$/.test(value(key)) ||
      !Number.isFinite(n) ||
      n < min ||
      n > 99999999.99
    ) {
      errors[key] = `Ingresa un importe entre ${min} y 99.999.999,99 COP, con máximo dos decimales.`
    }
  }

  for (const key of [
    'fecha_salida',
    'hora_salida',
    'fecha_llegada_estimada',
  ]) {
    if (has(key) && !value(key)) {
      errors[key] = 'Este campo es obligatorio.'
    }
  }

  if (
    value('fecha_salida') &&
    value('hora_salida') &&
    value('fecha_llegada_estimada')
  ) {
    const departure = Date.parse(
      `${value('fecha_salida')}T${value('hora_salida')}-05:00`,
    )

    const arrival = Date.parse(
      `${value('fecha_llegada_estimada')}-05:00`,
    )

    if (!Number.isFinite(departure) || !Number.isFinite(arrival)) {
      errors.fecha_llegada_estimada = 'Verifica las fechas y horas.'
    } else if (departure <= Date.now()) {
      errors.fecha_salida = 'La salida debe estar programada para una fecha y hora futuras.'
    } else if (arrival <= departure) {
      errors.fecha_llegada_estimada =
        'La llegada debe ser posterior a la salida.'
    }
  }

  return errors
}
