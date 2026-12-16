export type ProviderKind = 'free' | 'ads' | 'flatrate' | 'rent' | 'buy'
export type ProviderMap = Partial<Record<ProviderKind, string[]>>
export interface MovieSource {
  authorized?: boolean
  rights_evidence?: string
  license?: string
  credit?: string
  status?: string
  type?: string
  video_id?: string
  drive_id?: string
  vimeo_id?: string
  archive_id?: string
  media_url?: string
  region_status?: string
  collection?: string
  official_channel?: string
}
export interface MovieLanguages {
  audio_languages?: string[]
  subtitle_languages?: string[]
}
export interface Movie {
  id: string
  title: string
  original_title?: string
  year?: number
  runtime?: number
  duration_seconds?: number
  rating?: number | null
  overview?: string
  genres?: string[]
  cast?: string[]
  directors?: string[]
  writers?: string[]
  keywords?: string[]
  countries?: string[]
  poster?: string
  poster_fallback?: string
  source?: MovieSource
  source_records?: unknown[]
  languages?: MovieLanguages
  providers?: ProviderMap
  where_to_watch?: string
  metadata_status?: string
  playback_status?: string
}
