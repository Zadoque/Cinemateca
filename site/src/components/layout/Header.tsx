import type { HeaderProps } from '../../types/component-props.ts'
export default function Header({ favoritesOnly, favoritesCount, onExplore, onFavorites }: HeaderProps) {
  return (
    <header className="border-b border-white/10 bg-[#15181f]">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <button type="button" onClick={onExplore} className="flex min-h-11 items-center gap-2 rounded-lg text-left focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">
          <img data-brand-logo src="/logo.svg" alt="" width="44" height="44" />
          <span data-brand-word className="text-lg font-black tracking-tight text-[#edbd75] sm:text-xl">Cinemateca</span>
        </button>
        <nav aria-label="Navegação principal" className="flex min-w-0 flex-wrap gap-1">
          <button type="button" aria-pressed={!favoritesOnly} onClick={onExplore} className="min-h-11 rounded-lg px-3 text-sm font-medium text-stone-300 aria-pressed:bg-white/10 aria-pressed:text-white focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Explorar</button>
          <button type="button" aria-pressed={favoritesOnly} onClick={onFavorites} className="min-h-11 rounded-lg border border-[#edbd75]/40 px-3 text-sm font-medium text-[#edbd75] aria-pressed:bg-[#edbd75] aria-pressed:text-[#181b22] focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Minha lista ({favoritesCount})</button>
        </nav>
      </div>
    </header>
  )
}
