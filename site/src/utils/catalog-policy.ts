import type { Movie } from '../types/movie.ts'

export const MIN_RUNTIME_MINUTES = 40
export const MIN_RELEASE_YEAR = 1965
export function eligibleRuntime(movie: Movie) {
  return typeof movie.runtime === 'number' && Number.isFinite(movie.runtime)
    && movie.runtime >= MIN_RUNTIME_MINUTES
    && (movie.duration_seconds == null || (Number.isFinite(movie.duration_seconds)
      && movie.duration_seconds >= MIN_RUNTIME_MINUTES * 60))
}
export function eligibleYear(movie: Movie) {
  return typeof movie.year === 'number' && Number.isInteger(movie.year) && movie.year >= MIN_RELEASE_YEAR
}
export function eligibleMovie(movie: Movie) { return eligibleYear(movie) && eligibleRuntime(movie) }
export function eligibleLanguage(movie: Movie) {
  const languages = movie.languages ?? {}
  return [...(languages.audio_languages ?? []), ...(languages.subtitle_languages ?? [])]
    .some(language => language === 'pt' || language === 'es')
}
export function eligiblePublicMovie(movie: Movie) { return eligibleMovie(movie) && eligibleLanguage(movie) }
