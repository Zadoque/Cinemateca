import { useState } from 'react'
import type { FilterPanelProps } from '../../types/component-props.ts'
import { ALL, LANGUAGES, SORTS, RATINGS, RUNTIMES } from '../../utils/filter-options.ts'
import { activeFilterCount } from '../../utils/movie-search.ts'
import FilterSelect from './FilterSelect.tsx'
import ActorFilter from './ActorFilter.tsx'

export default function FilterPanel({ filters, options, onChange, onClear }: FilterPanelProps) {
  const [expanded, setExpanded] = useState(false)
  const count = activeFilterCount(filters)
  return (
    <section id="catalog-search" aria-label="Pesquisa e filtros" className="scroll-mt-4 rounded-2xl border border-white/10 bg-[#171a22] p-4 sm:p-5">
      <form onSubmit={event => event.preventDefault()} className="space-y-4">
        <label className="grid gap-2 text-sm font-semibold text-stone-200">
          Pesquisar filmes
          <input type="search" value={filters.query} onChange={event => onChange('query',event.target.value)}
            placeholder="Título, ator, diretor, tema ou ano de lançamento" autoComplete="off"
            className="min-h-12 w-full rounded-xl border border-white/20 bg-[#101217] px-4 text-base placeholder:text-stone-500 focus-visible:outline-2 focus-visible:outline-[#edbd75]" />
        </label>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <FilterSelect label="Gênero" value={filters.genre} options={[ALL,...options.genres]} onChange={value => onChange('genre',value)} />
          <FilterSelect label="Idioma" value={filters.language} options={LANGUAGES} onChange={value => onChange('language',value)} />
          <FilterSelect label="Ordenar" value={filters.sort} options={SORTS} onChange={value => onChange('sort',value)} />
        </div>
        <ActorFilter value={filters.actor} options={options.actors} onChange={value => onChange('actor',value)} />
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" aria-expanded={expanded} aria-controls="advanced-filters" onClick={() => setExpanded(value => !value)}
            className="min-h-11 rounded-lg border border-white/20 px-3 text-sm font-semibold pointer-fine:hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">
            {expanded ? 'Ocultar filtros avançados' : 'Mais filtros'}{count ? ' ('+count+' ativos)' : ''}
          </button>
          <button type="button" onClick={onClear} className="min-h-11 rounded-lg px-3 text-sm text-[#edbd75] underline focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Limpar filtros</button>
        </div>
        <div id="advanced-filters" hidden={!expanded} className={expanded ? 'grid grid-cols-1 gap-3 border-t border-white/10 pt-4 sm:grid-cols-3' : 'hidden'}>
          <FilterSelect label="Década" value={filters.decade} options={[ALL,...options.decades]} onChange={value => onChange('decade',value)} />
          <FilterSelect label="Nota mínima" value={filters.rating} options={RATINGS} onChange={value => onChange('rating',value)} />
          <FilterSelect label="Duração máxima" value={filters.runtime} options={RUNTIMES} onChange={value => onChange('runtime',value)} />
        </div>
      </form>
    </section>
  )
}
