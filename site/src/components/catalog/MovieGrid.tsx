import type { MovieGridProps } from '../../types/component-props.ts'
import MovieCard from './MovieCard.tsx'
export default function MovieGrid({ movies, favorites, onOpen, onToggle }: MovieGridProps) {
  return (
    <section aria-label="Filmes encontrados" className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6">
      {movies.map(movie => <MovieCard key={movie.id} movie={movie} favorite={favorites.has(movie.id)} onOpen={onOpen} onToggle={onToggle} />)}
    </section>
  )
}
