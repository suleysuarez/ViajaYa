import { Component, type ErrorInfo, type ReactNode } from 'react'
import { AlertTriangle, RefreshCw, Home } from 'lucide-react'
import logo from '../assets/images/viajaya-logo-400.webp'
import './ErrorBoundary.css'

type Props = {
  children: ReactNode
  onReload?: () => void
  onHome?: () => void
}

type State = {
  hasError: boolean
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = {
    hasError: false,
  }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('ViajaYa: error de interfaz', error, info.componentStack)
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="error-boundary" role="alert">
          <section className="error-boundary-card">
            <img src={logo} alt="ViajaYa" />

            <div className="error-boundary-icon">
              <AlertTriangle size={36} />
            </div>

            <h1>Algo salió mal</h1>

            <p>
              Ocurrió un error inesperado.
              Puedes recargar la página o regresar al inicio.
            </p>

            <div className="error-boundary-actions">
              <button onClick={this.props.onReload ?? (() => window.location.reload())}>
                <RefreshCw size={18} />
                Recargar página
              </button>

              <button
                className="secondary"
                onClick={this.props.onHome ?? (() => window.location.assign('/'))}
              >
                <Home size={18} />
                Volver al inicio
              </button>
            </div>
          </section>
        </main>
      )
    }

    return this.props.children
  }
}
