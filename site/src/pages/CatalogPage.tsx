import { useCallback, useDeferredValue, useMemo, useState } from 'react'
import type { Movie } from '../types/movie.ts'
import type { MovieFilters } from '../types/filters.ts'
import { useCatalog } from '../hooks/use-catalog.ts'
import { useFavorites } from '../hooks/use-favorites.ts'
import { catalogOptions, DEFAULT_FILTERS, filterMovies } from '../utils/movie-search.ts'
import { formatCount } from '../utils/movie-display.ts'
import Header from '../components/layout/Header.tsx'
import Hero from '../components/layout/Hero.tsx'
import Footer from '../components/layout/Footer.tsx'
import FilterPanel from '../components/filters/FilterPanel.tsx'
import MovieGrid from '../components/catalog/MovieGrid.tsx'
import CatalogState from '../components/catalog/CatalogState.tsx'
import MovieDialog from '../components/catalog/MovieDialog.tsx'
import ShareList from '../components/catalog/ShareList.tsx'
const PAGE_SIZE = 48
export default function CatalogPage() {
  const { movies, loading, error, retry } = useCatalog()
  const { favorites, toggle } = useFavorites()
  const [filters, setFilters] = useState<MovieFilters>({...DEFAULT_FILTERS})
  const [favoritesOnly, setFavoritesOnly] = useState(() => window.location.hash === '#minha-lista')
  const [visible, setVisible] = useState(PAGE_SIZE)
  const [selected, setSelected] = useState<Movie | null>(null)
  const deferredQuery = useDeferredValue(filters.query)
  const options = useMemo(() => catalogOptions(movies), [movies])
  const results = useMemo(() => filterMovies(favoritesOnly ? movies.filter(movie => favorites.has(movie.id)) : movies,
    {...filters, query: deferredQuery}), [movies, favoritesOnly, favorites, filters, deferredQuery])
  const displayed = useMemo(() => results.slice(0,visible), [results,visible])
  const openMovie = useCallback((movie: Movie) => setSelected(movie), [])
  const toggleFavorite = toggle
  function changeFilter(key: keyof MovieFilters, value: string) {
    setFilters(previous => ({...previous,[key]:value})); setVisible(PAGE_SIZE)
  }
  function clear() { setFilters({...DEFAULT_FILTERS}); setVisible(PAGE_SIZE) }
  function explore() { if (window.location.hash === '#minha-lista') window.history.replaceState(null,'',window.location.pathname+window.location.search); setFavoritesOnly(false); clear() }
  function showFavorites() { setFavoritesOnly(true); clear() }
  function jumpToCatalog() { explore(); document.getElementById('catalog-search')?.scrollIntoView({block:'start'}) }
  function random() { if (results.length) setSelected(results[Math.floor(Math.random()*results.length)]) }
  return (
    <>
      <a href="#catalog-search" className="sr-only focus:not-sr-only focus:fixed focus:z-50 focus:bg-[#edbd75] focus:p-3 focus:text-black">Ir para pesquisa</a>
      <Header favoritesOnly={favoritesOnly} favoritesCount={favorites.size} onExplore={explore} onFavorites={showFavorites} />
      <main className="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6 sm:py-8 lg:px-8">
        {!favoritesOnly && <Hero count={movies.length} onExplore={jumpToCatalog} onRandom={random} canRandom={!loading && !error && results.length>0} />}
        {favoritesOnly && <><h1 className="text-3xl font-black tracking-tight">Minha lista</h1><ShareList favorites={favorites} /></>}
        <FilterPanel filters={filters} options={options} onChange={changeFilter} onClear={clear} />
        <p role="status" aria-live="polite" className="text-sm text-stone-300">{loading ? 'Carregando catálogo…' : error ? 'Catálogo indisponível' : formatCount(results.length)+' títulos encontrados · '+formatCount(movies.length)+' no catálogo'}</p>
        <CatalogState loading={loading} error={error} favoritesOnly={favoritesOnly} empty={!results.length} onRetry={retry} onClear={clear} />
        {!loading && !error && results.length>0 && <MovieGrid movies={displayed} favorites={favorites} onOpen={openMovie} onToggle={toggleFavorite} />}
        {!loading && !error && visible<results.length && <div className="text-center"><button type="button" onClick={() => setVisible(value => value+PAGE_SIZE)} className="min-h-12 w-full rounded-xl border border-[#edbd75]/50 px-6 font-semibold text-[#edbd75] sm:w-auto focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Mostrar mais filmes</button></div>}
      </main>
      <Footer />
      {selected && <MovieDialog key={selected.id} movie={selected} favorite={favorites.has(selected.id)} onToggle={toggleFavorite} onClose={() => setSelected(null)} />}
    </>
  )
}
