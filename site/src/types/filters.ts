export interface MovieFilters {
  query: string
  genre: string
  decade: string
  rating: string
  runtime: string
  actor: string
  language: string
  sort: string
}
export interface FilterOption { value: string; label: string }
export interface CatalogOptions {
  genres: FilterOption[]
  decades: FilterOption[]
  actors: FilterOption[]
}

// Internal compatibility for existing catalog search consumers; not exposed as UI filters.
export interface SearchFilters extends Partial<MovieFilters> {
  availability?: string
  origin?: string
}
