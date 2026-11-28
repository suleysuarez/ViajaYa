import { useEffect, useState } from 'react'
export function useNavigation() {
  const current = () => location.hash.slice(1).split('?')[0] || 'inicio'
  const [page, setPage] = useState(current)
  useEffect(() => {
    const update = () => {
      setPage(current())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  return page
}
