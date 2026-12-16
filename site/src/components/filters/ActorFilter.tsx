import { useMemo, useState } from 'react'
import type { ActorFilterProps } from '../../types/component-props.ts'
import { searchActors } from '../../utils/movie-search.ts'

const PAGE_SIZE = 40

export default function ActorFilter({ value, options, onChange }: ActorFilterProps) {
  const [expanded, setExpanded] = useState(false)
  const [query, setQuery] = useState('')
  const [visible, setVisible] = useState(PAGE_SIZE)
  const matches = useMemo(() => searchActors(options,query),[options,query])
  const selected = options.find(option => option.value === value)
  function choose(next: string) {
    onChange(next)
    setExpanded(false)
    setQuery('')
    setVisible(PAGE_SIZE)
  }
  return (
    <div className="space-y-2">
      <p id="actor-filter-label" className="text-sm font-semibold text-stone-200">Ator ou atriz</p>
      <div className="flex items-center gap-2">
        <button type="button" aria-labelledby="actor-filter-label actor-selection" aria-expanded={expanded}
          aria-controls="actor-filter-options" onClick={() => setExpanded(open => !open)}
          className="flex min-h-12 min-w-0 flex-1 items-center justify-between gap-2 rounded-xl border border-white/20 bg-[#101217] px-4 text-left text-sm focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">
          <span id="actor-selection" className="truncate">{selected?.label ?? 'Escolher ator ou atriz'}</span>
          <span aria-hidden="true" className="shrink-0 text-[#edbd75]">{expanded ? '−' : '+'}</span>
        </button>
        {value && <button type="button" onClick={() => choose('')} aria-label="Remover filtro de ator ou atriz"
          className="min-h-12 shrink-0 rounded-lg border border-white/20 px-3 text-sm text-[#edbd75] focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Limpar</button>}
      </div>
      <div id="actor-filter-options" hidden={!expanded} className="space-y-2 rounded-xl border border-white/10 bg-[#101217] p-3">
        {expanded && <>
          <label className="grid gap-1.5 text-sm text-stone-300">
            Pesquisar nome
            <input type="search" autoComplete="off" value={query} placeholder="Ex.: Ana de Armas"
              onChange={event => { setQuery(event.target.value); setVisible(PAGE_SIZE) }}
              className="min-h-12 w-full rounded-lg border border-white/20 bg-[#1e222b] px-3 text-base focus-visible:outline-2 focus-visible:outline-[#edbd75]" />
          </label>
          <p role="status" className="text-xs text-stone-400">{matches.length.toLocaleString('pt-BR')} nomes · ordem alfabética</p>
          <ul className="max-h-64 space-y-1 overflow-y-auto overscroll-contain" aria-label="Atores e atrizes disponíveis">
            {matches.slice(0,visible).map(option => <li key={option.value}>
              <button type="button" aria-pressed={value === option.value} onClick={() => choose(option.value)}
                className="min-h-11 w-full rounded-lg px-3 text-left text-sm aria-pressed:bg-[#edbd75]/15 aria-pressed:text-[#edbd75] pointer-fine:hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">{option.label}</button>
            </li>)}
          </ul>
          {!matches.length && <p className="px-2 py-3 text-sm text-stone-400">Nenhum nome encontrado.</p>}
          {visible < matches.length && <button type="button" onClick={() => setVisible(count => count+PAGE_SIZE)}
            className="min-h-11 w-full rounded-lg border border-white/20 text-sm text-[#edbd75] focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Mostrar mais nomes</button>}
        </>}
      </div>
    </div>
  )
}
