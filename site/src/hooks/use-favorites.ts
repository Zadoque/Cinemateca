import { useCallback, useEffect, useState } from 'react'
import { readFavorites, saveFavorites } from '../services/preferences-service.ts'
export function useFavorites() {
  const [favorites, setFavorites] = useState(readFavorites)
  useEffect(() => saveFavorites(favorites), [favorites])
  const toggle = useCallback((id: string) => {
    setFavorites(previous => {
      const next = new Set(previous)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }, [])
  return { favorites, toggle }
}
