import { useMemo, useState } from 'react'
import type { Movie } from '../types/movie.ts'
import type { SharedListPageProps } from '../types/shared-list.ts'
import { useSharedList } from '../hooks/use-shared-list.ts'
import { useCatalog } from '../hooks/use-catalog.ts'
import { useFavorites } from '../hooks/use-favorites.ts'
import { resolveSharedMovies } from '../utils/shared-list.ts'
import { filterMovies } from '../utils/movie-search.ts'
import Header from '../components/layout/Header.tsx'
import Footer from '../components/layout/Footer.tsx'
import MovieGrid from '../components/catalog/MovieGrid.tsx'
import MovieDialog from '../components/catalog/MovieDialog.tsx'
import CatalogState from '../components/catalog/CatalogState.tsx'

const PAGE_SIZE = 48
export default function SharedListPage({token}: SharedListPageProps) {
  const shared = useSharedList(token)
  const catalog = useCatalog()
  const {favorites,toggle} = useFavorites()
  const [visible,setVisible] = useState(PAGE_SIZE)
  const [selected,setSelected] = useState<Movie | null>(null)
  const resolved = useMemo(() => resolveSharedMovies(catalog.movies,shared.data?.ids ?? []),[catalog.movies,shared.data])
  const movies = useMemo(() => filterMovies(resolved.available),[resolved])
  const loading = shared.loading || catalog.loading
  function explore() { window.location.hash = ''; window.scrollTo(0,0) }
  function myList() { window.location.hash = 'minha-lista'; window.scrollTo(0,0) }

  return (
    <>
      <Header favoritesOnly={false} favoritesCount={favorites.size} onExplore={explore} onFavorites={myList} />
      <main className="mx-auto min-h-[65dvh] max-w-7xl space-y-5 px-4 py-5 sm:px-6 sm:py-8 lg:px-8">
        <section className="space-y-3 rounded-2xl border border-white/10 bg-linear-to-br from-[#292521] via-[#1b1e25] to-[#13161d] p-5 sm:p-8">
          <p className="text-xs font-semibold tracking-widest text-[#edbd75] uppercase">Lista compartilhada</p>
          <h1 className="text-3xl font-black tracking-tight break-words sm:text-4xl">{shared.data?'Olha a lista que '+shared.data.name+' te enviou!':'Uma lista de filmes para você'}</h1>
          <p className="text-sm leading-relaxed text-stone-300">Escolha um filme para assistir ou adicione seus preferidos à sua própria lista.</p>
          {!loading && !shared.error && !catalog.error && shared.data && <p role="status" className="text-sm font-semibold text-[#edbd75]">{movies.length.toLocaleString('pt-BR')} filmes disponíveis de {shared.data.ids.length.toLocaleString('pt-BR')} compartilhados.</p>}
          <button type="button" onClick={explore} className="min-h-11 rounded-lg border border-[#edbd75]/50 px-4 text-sm font-semibold text-[#edbd75] focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Explorar catálogo completo</button>
        </section>
        {shared.error ? <section role="alert" className="rounded-xl border border-white/15 p-5"><h2 className="font-bold">Lista indisponível</h2><p className="mt-2 text-sm text-stone-300">{shared.error}</p></section> :
          <CatalogState loading={loading} error={catalog.error} favoritesOnly={false} empty={false} onRetry={catalog.retry} onClear={explore} />}
        {!loading && !shared.error && !catalog.error && shared.data && <>
          {resolved.missing>0 && <p role="status" className="rounded-lg border border-amber-200/20 bg-amber-200/5 p-3 text-sm text-amber-200">{resolved.missing} {resolved.missing===1?'filme não está mais disponível':'filmes não estão mais disponíveis'} no catálogo atual.</p>}
          {movies.length===0 && <p className="rounded-lg border border-white/10 p-4 text-sm text-stone-300">Nenhum dos filmes desta lista está disponível no momento.</p>}
          <MovieGrid movies={movies.slice(0,visible)} favorites={favorites} onOpen={setSelected} onToggle={toggle} />
          {visible<movies.length && <div className="text-center"><button type="button" onClick={() => setVisible(value => value+PAGE_SIZE)} className="min-h-12 rounded-xl border border-[#edbd75]/50 px-5 font-semibold text-[#edbd75] focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Mostrar mais filmes</button></div>}
        </>}
      </main>
      <Footer />
      {selected && <MovieDialog key={selected.id} movie={selected} favorite={favorites.has(selected.id)} onToggle={toggle} onClose={() => setSelected(null)} />}
    </>
  )
}
