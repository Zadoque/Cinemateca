import type { Movie } from '../types/movie.ts'
import type { CatalogOptions, MovieFilters, SearchFilters } from '../types/filters.ts'
import { canPlay } from './source-policy.ts'
import { norm } from './normalize.ts'

export const DEFAULT_FILTERS: MovieFilters = {
  query: '', genre: '', decade: '', rating: '', runtime: '', actor: '', language: '', sort: 'year',
}
const searchCache = new WeakMap<Movie, string>()
function searchable(movie: Movie) {
  const cached = searchCache.get(movie)
  if (cached !== undefined) return cached
  const value = norm([movie.title, movie.original_title, movie.overview, movie.year,
    ...(movie.cast ?? []), ...(movie.directors ?? []), ...(movie.writers ?? []),
    ...(movie.genres ?? []), ...(movie.keywords ?? [])].join(' '))
  searchCache.set(movie, value)
  return value
}
export function filterMovies(movies: Movie[], filters: SearchFilters = {}) {
  const tokens = norm(filters.query).trim().split(/\s+/).filter(Boolean)
  const actor = actorKey(filters.actor)
  const sort = filters.sort ?? DEFAULT_FILTERS.sort
  return movies.filter(movie => {
    const audio = movie.languages?.audio_languages ?? []
    const subs = movie.languages?.subtitle_languages ?? []
    const languages = [...audio, ...subs]
    const language = filters.language
    const matchLanguage = !language
      || (language === 'pt-es' ? languages.some(l => l === 'pt' || l === 'es')
        : language === 'unknown' ? languages.length === 0
        : language.startsWith('audio-') ? audio.includes(language.slice(6))
        : language.startsWith('sub-') ? subs.includes(language.slice(4)) : languages.includes(language))
    const origin = filters.origin
    const matchOrigin = !origin || (origin === 'pdf' ? !!movie.source_records?.length
      : origin === 'other' ? !movie.source_records?.length : movie.source?.collection === origin)
    const providers = movie.providers ?? {}
    const matchAvailability = !filters.availability || (filters.availability === 'internal' ? canPlay(movie)
      : filters.availability === 'free' ? !!(providers.free?.length || providers.ads?.length)
        : Object.values(providers).some(value => value?.length))
    return matchLanguage && matchOrigin && matchAvailability
      && (!actor || (movie.cast ?? []).some(name => actorKey(name) === actor))
      && tokens.every(token => searchable(movie).includes(token))
      && (!filters.genre || movie.genres?.includes(filters.genre))
      && (!filters.decade || (movie.year && Math.floor(movie.year / 10) * 10 === Number(filters.decade)))
      && (!filters.rating || (movie.rating != null && movie.rating >= Number(filters.rating)))
      && (!filters.runtime || (movie.runtime && movie.runtime <= Number(filters.runtime)))
  }).sort((a,b) => (sort === 'rating' ? (b.rating ?? -1) - (a.rating ?? -1)
    : sort === 'year' ? (b.year ?? 0) - (a.year ?? 0) : 0) || a.title.localeCompare(b.title, 'pt-BR'))
}
const actorKey = (name: unknown) => norm(name).trim().replace(/\s+/g,' ')
export function actorOptions(movies: Movie[]) {
  const names = new Map<string, string>()
  for (const movie of movies) {
    for (const name of movie.cast ?? []) {
      const label = name.trim().replace(/\s+/g,' ')
      const key = actorKey(label)
      if (key && !names.has(key)) names.set(key,label)
    }
  }
  return [...names].map(([value,label]) => ({value,label}))
    .sort((a,b) => a.label.localeCompare(b.label,'pt-BR',{sensitivity:'base'}) || a.label.localeCompare(b.label,'pt-BR'))
}
export function searchActors(options: CatalogOptions['actors'], query: string) {
  const tokens = actorKey(query).split(' ').filter(Boolean)
  return options.filter(option => tokens.every(token => option.value.includes(token)))
}
export function catalogOptions(movies: Movie[]): CatalogOptions {
  const choices = (values: string[]) => [...new Set(values.filter(Boolean))]
    .sort((a,b) => a.localeCompare(b, 'pt-BR')).map(value => ({ value, label: value }))
  return {
    genres: choices(movies.flatMap(movie => movie.genres ?? [])),
    actors: actorOptions(movies),
    decades: [...new Set(movies.flatMap(movie => movie.year ? [Math.floor(movie.year / 10) * 10] : []))]
      .sort((a,b) => b-a).map(value => ({ value: String(value), label: value + '–' + (value+9) })),
  }
}
export function activeFilterCount(filters: MovieFilters) {
  return Object.entries(filters).filter(([key,value]) => key !== 'query' && key !== 'sort' && Boolean(value)).length
}
