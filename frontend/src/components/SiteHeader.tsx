/**
 * M?dulo: SiteHeader
 * Autor: [pendiente]
 * Descripci?n: Encabezado global compartido por las vistas p?blicas y de autenticaci?n.
 */
import { Menu, X, ArrowUpRight, UserRound, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { AdminNotifications } from './AdminNotifications'
import type { Token } from '../services/api'
import type { Member } from '../types/travel'
import { ROUTES } from '../constants/routes'
import logo from '../assets/images/viajaya-logo-400.webp'

type Props = {
  page: string
  member: Member | null
  isAdmin: boolean
  menu: boolean
  setMenu: (next: boolean | ((current: boolean) => boolean)) => void
  controls: React.ReactNode
  token?: Token
  sidebarExpanded?: boolean
  onToggleSidebar?: () => void
}

export function SiteHeader({
  page,
  member,
  isAdmin,
  menu,
  setMenu,
  controls,
  token,
  sidebarExpanded = true,
  onToggleSidebar,
}: Props) {
  const close = () => setMenu(false)
  return (
    <header className={isAdmin ? 'site-header site-header--admin' : 'site-header'}>
      <div className="site-header-glow site-header-glow--blue" aria-hidden="true" />
      <div className="site-header-glow site-header-glow--red" aria-hidden="true" />
      <div className={isAdmin ? 'wrap nav site-nav site-nav--admin' : 'wrap nav site-nav'}>
        <div className="site-brand-cluster">
          <a
            className="site-brand"
            href={isAdmin ? ROUTES.admin : ROUTES.inicio}
            aria-label={isAdmin ? 'ViajaYa, administraci?n' : 'ViajaYa, inicio'}
            onClick={close}
          >
            <img className="logo" src={logo} alt="ViajaYa" width={400} height={133} />
          </a>

          {isAdmin && onToggleSidebar && (
            <button
              type="button"
              className="site-sidebar-toggle"
              aria-label={sidebarExpanded ? 'Contraer menú lateral' : 'Expandir menú lateral'}
              title={sidebarExpanded ? 'Contraer menú lateral' : 'Expandir menú lateral'}
              aria-expanded={sidebarExpanded}
              onClick={onToggleSidebar}
            >
              {sidebarExpanded ? (
                <PanelLeftClose size={18} aria-hidden="true" />
              ) : (
                <PanelLeftOpen size={18} aria-hidden="true" />
              )}
            </button>
          )}
        </div>

        <button
          type="button"
          className="menu icon site-menu-toggle"
          aria-expanded={menu}
          aria-controls="site-primary-navigation"
          aria-label={menu ? 'Cerrar men?' : 'Abrir men?'}
          onClick={() => setMenu((current) => !current)}
        >
          {menu ? <X size={21} /> : <Menu size={21} />}
        </button>

        <nav
          id="site-primary-navigation"
          className={menu ? 'site-navigation open' : 'site-navigation'}
          aria-label="Navegaci?n principal"
        >
          <div className="site-navigation-links">
            {isAdmin ? (
              <a
                className="site-nav-link site-nav-link-active"
                href={ROUTES.admin}
                aria-current="page"
                onClick={close}
              >
                <span className="site-nav-indicator" aria-hidden="true" />
                Administración
              </a>
            ) : (
              <>
                <a
                  className={page === 'inicio' ? 'site-nav-link site-nav-link-active' : 'site-nav-link'}
                  href={ROUTES.inicio}
                  aria-current={page === 'inicio' ? 'page' : undefined}
                  onClick={close}
                >
                  {page === 'inicio' && <span className="site-nav-indicator" aria-hidden="true" />}
                  Buscar viajes
                </a>
                <a
                  className={page === 'destinos' ? 'site-nav-link site-nav-link-active' : 'site-nav-link'}
                  href={ROUTES.destinos}
                  aria-current={page === 'destinos' ? 'page' : undefined}
                  onClick={close}
                >
                  {page === 'destinos' && <span className="site-nav-indicator" aria-hidden="true" />}
                  Destinos
                </a>
                {member?.role === 'cliente' && (
                  <a
                    className={page === 'cuenta' ? 'site-nav-link site-nav-link-active' : 'site-nav-link'}
                    href={ROUTES.cuenta}
                    aria-current={page === 'cuenta' ? 'page' : undefined}
                    onClick={close}
                  >
                    {page === 'cuenta' && <span className="site-nav-indicator" aria-hidden="true" />}
                    Mis viajes
                  </a>
                )}
                {member?.role === 'cliente' && (
                  <a
                    className={page === 'perfil' ? 'site-nav-link site-nav-link-active' : 'site-nav-link'}
                    href={ROUTES.perfil}
                    aria-current={page === 'perfil' ? 'page' : undefined}
                    onClick={close}
                  >
                    {page === 'perfil' && <span className="site-nav-indicator" aria-hidden="true" />}
                    Mi perfil
                  </a>
                )}
              </>
            )}
          </div>

          <div className="site-navigation-actions">
            {member ? (
              <>
                {isAdmin && token && (
                  <AdminNotifications key={member.email || member.name} token={token} account={member.email} />
                )}
                <div className="site-account-controls">{controls}</div>
              </>
            ) : (
              <>
                <a className="site-login-link" href={ROUTES.ingresar} onClick={close}>
                  <span className="site-login-icon" aria-hidden="true">
                    <UserRound size={16} />
                  </span>
                  Ingresar
                </a>
                <a className="site-register-link" href={ROUTES.registro} onClick={close}>
                  Crear cuenta
                  <ArrowUpRight size={15} aria-hidden="true" />
                </a>
              </>
            )}
          </div>
        </nav>
      </div>
    </header>
  )
}
