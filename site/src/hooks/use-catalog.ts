import { useEffect, useState } from 'react'
import type { Movie } from '../types/movie.ts'
import { loadCatalog } from '../services/catalog-service.ts'
export function useCatalog() {
  const [movies, setMovies] = useState<Movie[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError(null)
    loadCatalog(controller.signal).then(result => {
      if (!controller.signal.aborted) setMovies(result)
    }).catch(() => {
      if (!controller.signal.aborted) setError('Não foi possível carregar o catálogo.')
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false)
    })
    return () => controller.abort()
  }, [attempt])
  return { movies, loading, error, retry: () => setAttempt(value => value+1) }
}
