import type { Movie } from '../types/movie.ts'
import { eligiblePublicMovie } from '../utils/catalog-policy.ts'
import { attachSources, canPlay } from '../utils/source-policy.ts'
function isMovie(value: unknown): value is Movie {
  if (!value || typeof value !== 'object') return false
  const movie = value as Partial<Movie>
  return typeof movie.id === 'string' && typeof movie.title === 'string'
}
async function readMovies(path: string, signal?: AbortSignal) {
  const response = await fetch(path, { signal })
  if (!response.ok) throw new Error('Falha ao carregar catálogo')
  const data: unknown = await response.json()
  if (!Array.isArray(data)) throw new Error('Formato do catálogo inválido')
  return data.filter(isMovie)
}
export async function loadCatalog(signal?: AbortSignal) {
  const movies = (await readMovies('/data/catalog.json', signal))
    .filter(movie => canPlay(movie) && eligiblePublicMovie(movie))
  try {
    const sources = await readMovies('/data/playable.json', signal)
    return attachSources(movies, sources).filter(movie => canPlay(movie) && eligiblePublicMovie(movie))
  } catch (error) {
    if (signal?.aborted) throw error
    return movies
  }
}
