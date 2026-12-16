import { memo } from 'react'
import type { MovieCardProps } from '../../types/component-props.ts'
import { languageSummary, movieMeta } from '../../utils/movie-display.ts'
import MoviePoster from './MoviePoster.tsx'

function MovieCard({ movie, favorite, onOpen, onToggle }: MovieCardProps) {
  return (
    <article className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-white/10 bg-[#191d25]">
      <button type="button" aria-label={'Detalhes de '+movie.title} onClick={() => onOpen(movie)}
        className="aspect-[2/3] w-full overflow-hidden bg-[#262a34] focus-visible:outline-2 focus-visible:outline-offset-[-3px] focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">
        <MoviePoster key={movie.id + ':' + movie.poster} movie={movie} />
      </button>
      <div className="flex flex-1 flex-col gap-2 p-2.5 sm:p-3">
        <h2 className="text-sm leading-snug font-bold break-words sm:text-base">{movie.title}</h2>
        <p className="text-xs text-stone-400">{movieMeta(movie) || 'Metadados pendentes'}</p>
        <p className="text-xs leading-relaxed text-stone-300">{languageSummary(movie)}</p>
        {movie.source?.type === 'youtube' && movie.source.region_status !== 'API_AVAILABLE_BR' && <p className="text-xs text-amber-200">Disponibilidade no Brasil não confirmada</p>}
        <div className="mt-auto grid gap-2 pt-1">
          <button type="button" onClick={() => onOpen(movie)} aria-label={'Assistir '+movie.title}
            className="min-h-11 rounded-lg bg-[#edbd75] px-2 text-sm font-bold text-[#181b22] pointer-fine:hover:bg-[#f6d29c] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Assistir</button>
          <button type="button" aria-pressed={favorite} aria-label={(favorite ? 'Remover da lista: ' : 'Adicionar à lista: ')+movie.title}
            onClick={() => onToggle(movie.id)} className="min-h-11 rounded-lg border border-white/20 px-1 text-xs font-medium text-stone-200 aria-pressed:border-[#edbd75] aria-pressed:text-[#edbd75] pointer-fine:hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">{favorite ? '✓ Na minha lista' : '+ Minha lista'}</button>
        </div>
      </div>
    </article>
  )
}
export default memo(MovieCard)
