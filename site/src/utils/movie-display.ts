import type { Movie } from '../types/movie.ts'
const langName = (code: string) => {
  try { return new Intl.DisplayNames(['pt-BR'], { type: 'language' }).of(code) || code }
  catch { return code }
}
export function languageSummary(movie: Movie) {
  const audio = movie.languages?.audio_languages ?? []
  const subtitles = movie.languages?.subtitle_languages ?? []
  return [audio.length ? 'Áudio: ' + audio.map(langName).join(', ') : '',
    subtitles.length ? 'Legendas declaradas: ' + subtitles.map(langName).join(', ') : '']
    .filter(Boolean).join(' · ') || 'Idioma do vídeo não identificado'
}
export function movieMeta(movie: Movie) {
  return [movie.year, movie.runtime ? movie.runtime + ' min' : null,
    movie.rating != null ? 'TMDB ' + movie.rating.toFixed(1) : null].filter(Boolean).join(' · ')
}
export const formatCount = (count: number) => count.toLocaleString('pt-BR')
