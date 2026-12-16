import type { CatalogStateProps } from '../../types/component-props.ts'
export default function CatalogState({ loading, error, favoritesOnly, empty, onRetry, onClear }: CatalogStateProps) {
  if (loading) return <div role="status" className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
    <span className="sr-only">Carregando catálogo...</span>
    {Array.from({length: 10},(_,index) => <div aria-hidden="true" key={index} className="aspect-[2/3] rounded-xl bg-white/5 motion-safe:animate-pulse" />)}
  </div>
  if (error) return <section role="alert" className="rounded-2xl border border-white/15 p-6 text-center">
    <h2 className="font-bold">{error}</h2><p className="mt-2 text-sm text-stone-400">Verifique sua conexão e tente novamente.</p>
    <button type="button" onClick={onRetry} className="mt-4 min-h-11 rounded-lg bg-[#edbd75] px-4 font-bold text-[#181b22] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Tentar novamente</button>
  </section>
  if (empty) return <section className="rounded-2xl border border-white/15 p-6 text-center">
    <h2 className="font-bold">{favoritesOnly ? 'Nenhum favorito nesta seleção' : 'Nenhum filme encontrado'}</h2>
    <p className="mt-2 text-sm text-stone-400">{favoritesOnly ? 'Adicione filmes à sua lista ou ajuste os filtros.' : 'Experimente outro título ou remova os filtros.'}</p>
    <button type="button" onClick={onClear} className="mt-4 min-h-11 rounded-lg border border-[#edbd75]/50 px-4 font-medium text-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Limpar filtros</button>
  </section>
  return null
}
