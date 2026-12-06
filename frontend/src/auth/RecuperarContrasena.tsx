/**
 * Módulo: RecuperarContrasena
 * Autor: [pendiente]
 * Descripción: Flujo de recuperación de contraseña en pasos con Clerk (reset_password_email_code).
 * Modificado por: Antigravity
 */
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useSignIn } from '@clerk/react'
import { ArrowLeft, CheckCircle2, Eye, EyeOff } from 'lucide-react'
import { Notice } from '../components/UI'
import logo from '../assets/images/viajaya-logo-600.webp'
import { go } from '../utils/format'
import { ROUTES } from '../constants/routes'
import '../pages/auth-premium.css'

type Step = 'email' | 'reset' | 'success'

type ClerkLikeError = {
  code?: string
  message?: string
  longMessage?: string
  status?: number
}

const MIN_PASSWORD_LENGTH = 15
const RESEND_COOLDOWN_SECONDS = 30

function extractClerkError(error: unknown): ClerkLikeError {
  if (!error || typeof error !== 'object') return {}
  const record = error as Record<string, unknown>

  if (Array.isArray(record.errors) && record.errors.length > 0) {
    const first = record.errors[0] as Record<string, unknown>
    return {
      code: typeof first?.code === 'string' ? first.code : undefined,
      message: typeof first?.message === 'string' ? first.message : undefined,
      longMessage: typeof first?.longMessage === 'string' ? first.longMessage : undefined,
      status: typeof record.status === 'number' ? record.status : undefined,
    }
  }

  return {
    code: typeof record.code === 'string' ? record.code : undefined,
    message: typeof record.message === 'string' ? record.message : undefined,
    longMessage: typeof record.longMessage === 'string' ? record.longMessage : undefined,
    status: typeof record.status === 'number' ? record.status : undefined,
  }
}

function isRateLimitError(err: ClerkLikeError): boolean {
  return err.status === 429 || err.code === 'too_many_requests'
}

function isIdentifierNotFound(err: ClerkLikeError): boolean {
  return (
    err.code === 'form_identifier_not_found' ||
    err.code === 'identifier_not_found'
  )
}

function isNoPasswordAccountError(err: ClerkLikeError): boolean {
  if (
    err.code === 'strategy_for_user_invalid' ||
    err.code === 'form_password_not_set' ||
    err.code === 'verification_strategy_not_available' ||
    err.code === 'reset_password_not_available'
  ) {
    return true
  }
  const text = `${err.message ?? ''} ${err.longMessage ?? ''}`.toLowerCase()
  return (
    text.includes('strategy') ||
    text.includes('no password') ||
    text.includes('oauth')
  )
}

function translateResetError(err: ClerkLikeError, fallback: string): string {
  const code = err.code ?? ''
  if (code === 'form_code_incorrect' || code === 'verification_failed') {
    return 'El código es incorrecto. Verifica los dígitos e inténtalo de nuevo.'
  }
  if (code === 'verification_expired') {
    return 'El código ya venció. Solicita uno nuevo para continuar.'
  }
  if (
    code === 'form_password_length_too_short' ||
    code === 'form_password_pwned' ||
    code === 'form_password_not_strong_enough' ||
    code === 'form_password_validation_failed'
  ) {
    if (code === 'form_password_length_too_short') {
      return `La contraseña debe tener al menos ${MIN_PASSWORD_LENGTH} caracteres.`
    }
    if (code === 'form_password_pwned') {
      return 'Esta contraseña aparece en filtraciones conocidas. Elige otra más segura.'
    }
    return 'La contraseña no cumple con las reglas de seguridad requeridas.'
  }
  return fallback
}

function RecuperarContrasenaForm() {
  const { signIn, fetchStatus } = useSignIn()

  const [step, setStep] = useState<Step>('email')
  const [email, setEmail] = useState('')
  const CODE_LENGTH = 6
  const [codeDigits, setCodeDigits] = useState<string[]>(Array(CODE_LENGTH).fill(''))
  const code = codeDigits.join('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)

  const [submitting, setSubmitting] = useState(false)
  const [rateLimited, setRateLimited] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [neutralNotice, setNeutralNotice] = useState<string | null>(null)
  const [hasValidAccount, setHasValidAccount] = useState(false)
  const [cooldown, setCooldown] = useState(0)

  const isSubmittingRef = useRef(false)
  const emailInputRef = useRef<HTMLInputElement>(null)
  const codeInputRefs = useRef<Array<HTMLInputElement | null>>([])

  const busy = submitting || fetchStatus === 'fetching'

  useEffect(() => {
    if (step === 'email') {
      emailInputRef.current?.focus()
    } else if (step === 'reset') {
      codeInputRefs.current[0]?.focus()
    }
  }, [step])

  useEffect(() => {
    if (cooldown <= 0) return
    const timer = window.setInterval(() => {
      setCooldown((prev) => (prev <= 1 ? 0 : prev - 1))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [cooldown])

  useEffect(() => {
    if (step !== 'success') return
    const timer = window.setTimeout(() => {
      go('sesion')
    }, 900)
    return () => window.clearTimeout(timer)
  }, [step])

  const sendResetCode = async (targetEmail: string) => {
    if (!signIn || isSubmittingRef.current || rateLimited) return

    isSubmittingRef.current = true
    setSubmitting(true)
    setError(null)

    try {
      const createResult = await signIn.create({ identifier: targetEmail })
      if (createResult.error) {
        const parsed = extractClerkError(createResult.error)
        if (isRateLimitError(parsed)) {
          setRateLimited(true)
          setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
          return
        }
        if (isIdentifierNotFound(parsed)) {
          setHasValidAccount(false)
          setNeutralNotice('Si el correo está registrado, te enviamos un código')
          setCooldown(RESEND_COOLDOWN_SECONDS)
          setStep('reset')
          return
        }
        setError(translateResetError(parsed, 'No pudimos iniciar la recuperación. Inténtalo de nuevo.'))
        return
      }

      const sendResult = await signIn.resetPasswordEmailCode.sendCode()
      if (sendResult.error) {
        const parsed = extractClerkError(sendResult.error)
        if (isRateLimitError(parsed)) {
          setRateLimited(true)
          setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
          return
        }
        if (isNoPasswordAccountError(parsed)) {
          setError('Esta cuenta no usa contraseña. Entra con Google o con el código que te enviamos.')
          return
        }
        if (isIdentifierNotFound(parsed)) {
          setHasValidAccount(false)
          setNeutralNotice('Si el correo está registrado, te enviamos un código')
          setCooldown(RESEND_COOLDOWN_SECONDS)
          setStep('reset')
          return
        }
        setError(translateResetError(parsed, 'No pudimos enviar el código. Inténtalo de nuevo.'))
        return
      }

      setHasValidAccount(true)
      setNeutralNotice('Si el correo está registrado, te enviamos un código')
      setCooldown(RESEND_COOLDOWN_SECONDS)
      setStep('reset')
    } catch (unknownError) {
      const parsed = extractClerkError(unknownError)
      if (isRateLimitError(parsed)) {
        setRateLimited(true)
        setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
      } else {
        setError('Ocurrió un problema de conexión. Inténtalo de nuevo.')
      }
    } finally {
      isSubmittingRef.current = false
      setSubmitting(false)
    }
  }

  const handleEmailSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (busy || rateLimited || isSubmittingRef.current) return

    const trimmedEmail = email.trim()
    if (!trimmedEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setError('Escribe un correo electrónico válido.')
      return
    }

    setEmail(trimmedEmail)
    await sendResetCode(trimmedEmail)
  }

  const handleResend = async () => {
    if (cooldown > 0 || busy || rateLimited || isSubmittingRef.current) return
    if (!hasValidAccount) {
      setNeutralNotice('Si el correo está registrado, te enviamos un código')
      setCooldown(RESEND_COOLDOWN_SECONDS)
      return
    }
    await sendResetCode(email.trim())
  }

  const handleResetSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!signIn || busy || rateLimited || isSubmittingRef.current) return

    const trimmedCode = code.trim()
    if (!trimmedCode) {
      setError('Ingresa el código de verificación que recibiste por correo.')
      return
    }

    if (password.length < MIN_PASSWORD_LENGTH) {
      setError(`La contraseña debe tener al menos ${MIN_PASSWORD_LENGTH} caracteres.`)
      return
    }

    if (password !== confirmPassword) {
      setError('Las contraseñas no coinciden.')
      return
    }

    if (!hasValidAccount) {
      setError('El código es incorrecto o ya venció. Verifica o solicita uno nuevo.')
      return
    }

    isSubmittingRef.current = true
    setSubmitting(true)
    setError(null)

    try {
      if (signIn.status !== 'needs_new_password') {
        const verifyResult = await signIn.resetPasswordEmailCode.verifyCode({
          code: trimmedCode,
        })
        if (verifyResult.error) {
          const parsed = extractClerkError(verifyResult.error)
          if (isRateLimitError(parsed)) {
            setRateLimited(true)
            setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
            return
          }
          setError(
            translateResetError(
              parsed,
              'El código es incorrecto o ya venció. Verifica o solicita uno nuevo.',
            ),
          )
          return
        }
      }

      const submitResult = await signIn.resetPasswordEmailCode.submitPassword({
        password,
      })
      if (submitResult.error) {
        const parsed = extractClerkError(submitResult.error)
        if (isRateLimitError(parsed)) {
          setRateLimited(true)
          setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
          return
        }
        setError(
          translateResetError(
            parsed,
            'No se pudo actualizar la contraseña. Verifica las reglas de seguridad.',
          ),
        )
        return
      }

      const finalizeResult = await signIn.finalize()
      if (finalizeResult?.error) {
        const parsed = extractClerkError(finalizeResult.error)
        if (isRateLimitError(parsed)) {
          setRateLimited(true)
          setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
          return
        }
        setError('Contraseña cambiada, pero no pudimos iniciar sesión automáticamente.')
        return
      }

      setStep('success')
    } catch (unknownError) {
      const parsed = extractClerkError(unknownError)
      if (isRateLimitError(parsed)) {
        setRateLimited(true)
        setError('Demasiados intentos. Espera un momento e inténtalo de nuevo')
      } else {
        setError('Ocurrió un error al cambiar la contraseña. Inténtalo de nuevo.')
      }
    } finally {
      isSubmittingRef.current = false
      setSubmitting(false)
    }
  }

  const handleUseOtherEmail = () => {
    setError(null)
    setNeutralNotice(null)
    setCodeDigits(Array(CODE_LENGTH).fill(''))
    setPassword('')
    setConfirmPassword('')
    setHasValidAccount(false)
    setRateLimited(false)
    setStep('email')
  }

  if (step === 'success') {
    return (
      <div className="recover-flow" aria-live="polite">
        <div className="recover-success-icon" aria-hidden="true">
          <CheckCircle2 size={36} />
        </div>
        <h2 className="recover-title">Contraseña actualizada</h2>
        <p className="recover-subtitle">
          Tu nueva contraseña quedó guardada e iniciamos tu sesión. Redirigiendo a tu cuenta…
        </p>
        <button
          type="button"
          className="recover-primary-btn"
          onClick={() => go('sesion')}
        >
          Ir a mi cuenta
        </button>
      </div>
    )
  }

  if (step === 'email') {
    return (
      <form className="recover-flow" onSubmit={handleEmailSubmit} noValidate>
        <header className="recover-header">
          <h2 className="recover-title">Recuperar contraseña</h2>
          <p className="recover-subtitle">
            Escribe tu correo y te enviaremos un código para crear una nueva contraseña
          </p>
        </header>

        <div className="recover-field">
          <label htmlFor="recover-email" className="recover-label">
            Correo electrónico
          </label>
          <input
            ref={emailInputRef}
            id="recover-email"
            name="email"
            type="email"
            autoComplete="email"
            className="recover-input"
            placeholder="tu@correo.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? 'recover-error' : undefined}
          />
        </div>

        {error && (
          <p id="recover-error" className="recover-error" role="alert">
            {error}
          </p>
        )}

        <button
          type="submit"
          className="recover-primary-btn"
          disabled={busy || rateLimited}
        >
          {busy ? 'Enviando código…' : 'Enviar código'}
        </button>

        <div className="recover-footer">
          <a
            href={`/${ROUTES.ingresar.slice(1)}`}
            className="recover-link"
            onClick={(e) => {
              e.preventDefault()
              go('ingresar')
            }}
          >
            <ArrowLeft size={15} aria-hidden="true" />
            Volver a iniciar sesión
          </a>
        </div>
      </form>
    )
  }

  return (
    <form className="recover-flow" onSubmit={handleResetSubmit} noValidate>
      <header className="recover-header">
        <h2 className="recover-title">Nueva contraseña</h2>
        <p className="recover-subtitle">
          {neutralNotice ?? 'Si el correo está registrado, te enviamos un código'} ({email})
        </p>
      </header>

            <div className="recover-field">
        <p id="recover-code-label" className="recover-label">
          Código de verificación
        </p>
        <div className="recover-otp" role="group" aria-labelledby="recover-code-label">
          {codeDigits.map((digit, index) => (
            <input
              key={index}
              ref={(el) => { codeInputRefs.current[index] = el }}
              id={index === 0 ? 'recover-code' : undefined}
              className="recover-otp-input"
              type="text"
              inputMode="numeric"
              pattern="[0-9]*"
              maxLength={1}
              autoComplete={index === 0 ? 'one-time-code' : 'off'}
              aria-label={`Dígito ${index + 1} del código`}
              aria-invalid={error ? true : undefined}
              value={digit}
              onChange={(e) => {
                const raw = e.target.value.replace(/\D/g, '')
                if (!raw) {
                  setCodeDigits((prev) => {
                    const next = [...prev]
                    next[index] = ''
                    return next
                  })
                  return
                }
                // Handle paste/autofill of multiple chars
                const chars = raw.slice(0, CODE_LENGTH - index).split('')
                setCodeDigits((prev) => {
                  const next = [...prev]
                  chars.forEach((ch, i) => { next[index + i] = ch })
                  return next
                })
                const focusIndex = Math.min(index + chars.length, CODE_LENGTH - 1)
                codeInputRefs.current[focusIndex]?.focus()
              }}
              onKeyDown={(e) => {
                if (e.key === 'Backspace' && !codeDigits[index] && index > 0) {
                  codeInputRefs.current[index - 1]?.focus()
                  setCodeDigits((prev) => {
                    const next = [...prev]
                    next[index - 1] = ''
                    return next
                  })
                  e.preventDefault()
                } else if (e.key === 'ArrowLeft' && index > 0) {
                  codeInputRefs.current[index - 1]?.focus()
                  e.preventDefault()
                } else if (e.key === 'ArrowRight' && index < CODE_LENGTH - 1) {
                  codeInputRefs.current[index + 1]?.focus()
                  e.preventDefault()
                }
              }}
              onPaste={(e) => {
                const text = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, CODE_LENGTH)
                if (!text) return
                e.preventDefault()
                const chars = text.split('')
                setCodeDigits((prev) => {
                  const next = [...prev]
                  for (let i = 0; i < CODE_LENGTH; i++) next[i] = chars[i] ?? ''
                  return next
                })
                const focusIndex = Math.min(chars.length, CODE_LENGTH) - 1
                codeInputRefs.current[Math.max(0, focusIndex)]?.focus()
              }}
            />
          ))}
        </div>
      </div>

      <div className="recover-field">
        <label htmlFor="recover-password" className="recover-label">
          Nueva contraseña
        </label>
        <div className="recover-password-wrap">
          <input
            id="recover-password"
            name="password"
            type={showPassword ? 'text' : 'password'}
            autoComplete="new-password"
            className="recover-input recover-input--password"
            placeholder="Crea una contraseña segura"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-describedby="recover-password-hint"
            aria-invalid={error ? true : undefined}
          />
          <button
            type="button"
            className="recover-eye-btn"
            aria-label={showPassword ? 'Ocultar nueva contraseña' : 'Mostrar nueva contraseña'}
            onClick={() => setShowPassword((prev) => !prev)}
          >
            {showPassword ? <EyeOff size={18} aria-hidden="true" /> : <Eye size={18} aria-hidden="true" />}
          </button>
        </div>
        <p id="recover-password-hint" className="recover-hint">
          Debe tener al menos {MIN_PASSWORD_LENGTH} caracteres.
        </p>
      </div>

      <div className="recover-field">
        <label htmlFor="recover-confirm-password" className="recover-label">
          Confirmar contraseña
        </label>
        <div className="recover-password-wrap">
          <input
            id="recover-confirm-password"
            name="confirmPassword"
            type={showConfirm ? 'text' : 'password'}
            autoComplete="new-password"
            className="recover-input recover-input--password"
            placeholder="Repite la contraseña"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            aria-invalid={error ? true : undefined}
          />
          <button
            type="button"
            className="recover-eye-btn"
            aria-label={showConfirm ? 'Ocultar confirmación' : 'Mostrar confirmación'}
            onClick={() => setShowConfirm((prev) => !prev)}
          >
            {showConfirm ? <EyeOff size={18} aria-hidden="true" /> : <Eye size={18} aria-hidden="true" />}
          </button>
        </div>
      </div>

      {error && (
        <p id="recover-error" className="recover-error" role="alert">
          {error}
        </p>
      )}

      <button
        type="submit"
        className="recover-primary-btn"
        disabled={busy || rateLimited}
      >
        {busy ? 'Cambiando contraseña…' : 'Cambiar contraseña'}
      </button>

      <div className="recover-actions-row">
        <button
          type="button"
          className="recover-text-btn"
          disabled={cooldown > 0 || busy || rateLimited}
          onClick={handleResend}
        >
          {cooldown > 0 ? `Reenviar código (${cooldown} s)` : 'Reenviar código'}
        </button>

        <button
          type="button"
          className="recover-text-btn"
          disabled={busy}
          onClick={handleUseOtherEmail}
        >
          Usar otro correo
        </button>
      </div>

      <div className="recover-footer">
        <a
          href={`/${ROUTES.ingresar.slice(1)}`}
          className="recover-link"
          onClick={(e) => {
            e.preventDefault()
            go('ingresar')
          }}
        >
          <ArrowLeft size={15} aria-hidden="true" />
          Volver a iniciar sesión
        </a>
      </div>
    </form>
  )
}

export function RecuperarContrasena({ configured }: { configured: boolean }) {
  return (
    <main className="auth-premium-page">
      <div className="auth-landscape" aria-hidden="true" />
      <div className="auth-premium-wrap">
        <div className="auth-premium-grid">
          <section className="auth-brand">
            <p className="auth-premium-eyebrow">Transporte intermunicipal</p>
            <h1 className="auth-brand-title">
              Recupera tu
              <strong>acceso.</strong>
            </h1>
            <p className="auth-brand-description">
              Crea una nueva contraseña segura y continúa planeando tu próximo viaje con ViajaYa.
            </p>
          </section>

          <section
            className="auth-premium-panel"
            aria-label="Recuperar contraseña"
          >
            <div className="auth-premium-card">
              <div className="auth-card-brand">
                <img src={logo} alt="ViajaYa" width={600} height={201} />
              </div>

              {configured ? (
                <RecuperarContrasenaForm />
              ) : (
                <Notice>
                  La recuperación de contraseña con Clerk requiere configurar VITE_CLERK_PUBLISHABLE_KEY.
                </Notice>
              )}
            </div>
          </section>
        </div>
      </div>
    </main>
  )
}
