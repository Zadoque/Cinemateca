import type { Movie, MovieSource } from '../types/movie.ts'
import { norm } from './normalize.ts'

const VIDEO_ID = /^[A-Za-z0-9_-]{11}$/
const DRIVE_ID = /^[A-Za-z0-9_-]+$/
const VIMEO_ID = /^[0-9]{1,16}$/
const ARCHIVE_ID = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$/
export function commonsMedia(value?: string) {
  try {
    const url = new URL(value ?? '')
    return url.protocol === 'https:' && !url.username && !url.password && !url.port
      && ((url.hostname === 'upload.wikimedia.org' && url.pathname.startsWith('/wikipedia/commons/'))
        || (url.hostname === 'commons.wikimedia.org' && url.pathname.startsWith('/wiki/Special:Redirect/file/')))
      && /\.(webm|ogv|ogg|mp4)$/i.test(url.pathname)
  } catch { return false }
}
export function canPlay(movie: Movie) {
  const source = movie.source
  if (!source?.authorized || !source.rights_evidence || !source.license || !source.credit
    || !['AUTHORIZED_EMBED', 'AVAILABLE_METADATA_ONLY'].includes(source.status ?? '')) return false
  if (source.type === 'commons') return commonsMedia(source.media_url)
  if (source.type === 'youtube') return VIDEO_ID.test(source.video_id ?? '')
  if (source.type === 'vimeo') return source.status === 'AUTHORIZED_EMBED' && VIMEO_ID.test(source.vimeo_id ?? '')
  if (source.type === 'archive') return source.status === 'AUTHORIZED_EMBED' && ARCHIVE_ID.test(source.archive_id ?? '')
  return source.type === 'drive' && source.status === 'AVAILABLE_METADATA_ONLY' && DRIVE_ID.test(source.drive_id ?? '')
}
export function embedUrl(source: MovieSource) {
  if (source.type === 'youtube' && VIDEO_ID.test(source.video_id ?? ''))
    return 'https://www.youtube-nocookie.com/embed/' + source.video_id
  if (source.type === 'drive' && DRIVE_ID.test(source.drive_id ?? ''))
    return 'https://drive.google.com/file/d/' + source.drive_id + '/preview'
  if (source.type === 'vimeo' && VIMEO_ID.test(source.vimeo_id ?? ''))
    return 'https://player.vimeo.com/video/' + source.vimeo_id
  if (source.type === 'archive' && ARCHIVE_ID.test(source.archive_id ?? ''))
    return 'https://archive.org/embed/' + source.archive_id
  return null
}
const movieKey = (year: number | undefined, title: string | undefined) => String(year) + '|' + norm(title).trim()
export function attachSources(movies: Movie[], sources: Movie[]) {
  const all = movies.map(movie => ({ ...movie }))
  const byId = new Map(all.map((movie, index) => [movie.id, index]))
  const byTitle = new Map<string, number>()
  function indexTitle(movie: Movie, index: number) {
    for (const title of [movie.title, movie.original_title]) {
      if (!title) continue
      const key = movieKey(movie.year, title)
      if (!byTitle.has(key)) byTitle.set(key, index)
    }
  }
  all.forEach(indexTitle)
  for (const entry of sources) {
    if (!canPlay(entry)) continue
    const index = byId.get(entry.id) ?? byTitle.get(movieKey(entry.year, entry.original_title || entry.title))
    if (index !== undefined) all[index] = { ...all[index], source: entry.source }
    else {
      const newIndex = all.length
      all.push({ ...entry, metadata_status: 'source_documented', playback_status: 'unverified' })
      byId.set(entry.id, newIndex)
      indexTitle(entry, newIndex)
    }
  }
  return all
}
