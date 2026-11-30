import type { ReactNode } from 'react'
import { ArrowRight, CircleAlert, Ticket } from 'lucide-react'
export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="notice" role="status">
      <CircleAlert size={17} />
      <span>{children}</span>
    </div>
  )
}
export function Empty({
  title,
  children,
}: {
  title: string
  children: ReactNode
}) {
  return (
    <div className="empty">
      <Ticket />
      <h3>{title}</h3>
      <p>{children}</p>
    </div>
  )
}
export function LinkButton({
  href,
  children,
}: {
  href: string
  children: ReactNode
}) {
  const isBack =
    typeof children === 'string' &&
    children.toLowerCase().startsWith('volver')

  return (
    <a className="button" href={'#' + href}>
      {children}
      {!isBack && <ArrowRight size={17} />}
    </a>
  )
}
export function Title({ label, title }: { label: string; title: string }) {
  return (
    <div className="page-title">
      <small>{label}</small>
      <h1>{title}</h1>
    </div>
  )
}
