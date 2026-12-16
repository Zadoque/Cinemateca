const POSTER_HOSTS = new Set(['image.tmdb.org', 'upload.wikimedia.org', 'thumb.wikimedia.org', 'i.ytimg.com', 'img.youtube.com'])
const TMDB_HOSTS = new Set(['www.themoviedb.org', 'themoviedb.org'])
export function safeHttps(value?: string, hosts?: ReadonlySet<string>) {
  try {
    const url = new URL(value ?? '')
    if (url.protocol !== 'https:' || url.username || url.password || url.port || (hosts && !hosts.has(url.hostname))) return null
    return url.href
  } catch { return null }
}
export const safePoster = (value?: string) => safeHttps(value, POSTER_HOSTS)
export const safeWhereToWatch = (value?: string) => safeHttps(value, TMDB_HOSTS)
