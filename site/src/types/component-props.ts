import type { Movie, MovieSource } from './movie.ts'
import type { CatalogOptions, FilterOption, MovieFilters } from './filters.ts'

export interface HeaderProps {
  favoritesOnly: boolean
  favoritesCount: number
  onExplore: () => void
  onFavorites: () => void
}
export interface HeroProps { count: number; onExplore: () => void; onRandom: () => void; canRandom: boolean }
export interface FilterPanelProps {
  filters: MovieFilters
  options: CatalogOptions
  onChange: (key: keyof MovieFilters, value: string) => void
  onClear: () => void
}
export interface FilterSelectProps {
  label: string
  value: string
  options: FilterOption[]
  onChange: (value: string) => void
}
export interface MovieCardProps {
  movie: Movie
  favorite: boolean
  onOpen: (movie: Movie) => void
  onToggle: (id: string) => void
}
export interface MovieGridProps {
  movies: Movie[]
  favorites: ReadonlySet<string>
  onOpen: (movie: Movie) => void
  onToggle: (id: string) => void
}
export interface MovieDialogProps {
  movie: Movie
  favorite: boolean
  onToggle: (id: string) => void
  onClose: () => void
}
export interface MovieProps { movie: Movie }
export interface PlayerCreditsProps { source: MovieSource }
export interface CatalogStateProps {
  loading: boolean
  error: string | null
  favoritesOnly: boolean
  empty: boolean
  onRetry: () => void
  onClear: () => void
}

export interface ActorFilterProps {
  value: string
  options: FilterOption[]
  onChange: (value: string) => void
}
