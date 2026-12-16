export interface MovieFilters {
  query: string
  genre: string
  decade: string
  rating: string
  runtime: string
  availability: string
  language: string
  origin: string
  sort: string
}
export interface FilterOption { value: string; label: string }
export interface CatalogOptions {
  genres: FilterOption[]
  decades: FilterOption[]
  origins: FilterOption[]
}
