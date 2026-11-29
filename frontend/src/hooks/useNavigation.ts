import { useEffect, useState } from 'react'

export function useNavigation() {
  const current = () => {
    const hash = location.hash.slice(1).split('?')[0]
    const path = location.pathname.split('/')[1]

    if (hash === 'ingresar' || hash === 'registro') {
      history.replaceState(null, '', '/' + hash)
      return hash
    }

    if (hash) {
      if (path === 'ingresar' || path === 'registro') {
        history.replaceState(null, '', '/' + location.hash)
      }
      return hash
    }

    if (path === 'ingresar' || path === 'registro') {
      return path
    }

    return 'inicio'
  }

  const [page, setPage] = useState(current)

  useEffect(() => {
    const update = () => {
      setPage(current())
      window.scrollTo(0, 0)
    }

    window.addEventListener('hashchange', update)
    window.addEventListener('popstate', update)

    return () => {
      window.removeEventListener('hashchange', update)
      window.removeEventListener('popstate', update)
    }
  }, [])

  return page
}