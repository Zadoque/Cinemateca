import type { Movie } from '../types/movie.ts'

export function tokenFromHash(hash: string): string | null {
  return hash.startsWith('#lista=') ? hash.slice('#lista='.length) : null
}
export function sharedListUrl(origin: string, token: string) {
  const url = new URL('/',origin)
  url.hash = 'lista='+token
  return url.href
}
export function whatsappShareUrl(name: string, link: string) {
  const message = 'Olha a lista de filmes que '+name+' montou no cinemateca:\n'+link
  return 'https://wa.me/?text='+encodeURIComponent(message)
}
export function resolveSharedMovies(movies: Movie[], ids: readonly string[]) {
  const byId = new Map(movies.map(movie => [movie.id,movie]))
  const available: Movie[] = []
  let missing = 0
  for (const id of ids) {
    const movie = byId.get(id)
    if (movie) available.push(movie)
    else missing++
  }
  return { available, missing }
}
