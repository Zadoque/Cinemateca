import type { MovieDialogProps } from '../../types/component-props.ts'
import { useMovieDialog } from '../../hooks/use-movie-dialog.ts'
import { movieMeta } from '../../utils/movie-display.ts'
import MoviePlayer from '../player/MoviePlayer.tsx'
import MovieInformation from './MovieInformation.tsx'
export default function MovieDialog({ movie, favorite, onToggle, onClose }: MovieDialogProps) {
  const dialog = useMovieDialog(onClose)
  return (
    <dialog ref={dialog} aria-labelledby="movie-dialog-title" className="fixed inset-0 m-0 h-dvh max-h-dvh w-full max-w-none overflow-y-auto overscroll-contain bg-[#181b22] text-stone-100 backdrop:bg-black/80 sm:m-auto sm:h-auto sm:max-h-[94dvh] sm:w-[94vw] sm:max-w-5xl sm:rounded-2xl sm:border sm:border-white/15">
      <div className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-white/10 bg-[#181b22] px-4 py-3 sm:px-6">
        <p className="text-xs font-semibold tracking-wider text-[#edbd75] uppercase">Detalhes do filme</p>
        <button autoFocus type="button" onClick={onClose} className="min-h-11 rounded-lg border border-white/20 px-4 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Fechar</button>
      </div>
      <div className="space-y-5 px-4 py-5 sm:px-6 sm:py-7">
        <div><h2 id="movie-dialog-title" className="text-2xl font-black tracking-tight sm:text-3xl">{movie.title}</h2>
          <p className="mt-2 text-sm text-stone-400">{movieMeta(movie)}</p></div>
        {movie.overview && <section><h3 className="text-lg font-bold">Sinopse</h3><p className="mt-2 text-sm leading-relaxed text-stone-300 sm:text-base">{movie.overview}</p></section>}
        <MoviePlayer movie={movie} />
        <button type="button" aria-pressed={favorite} onClick={() => onToggle(movie.id)} className="min-h-11 rounded-lg border border-[#edbd75]/50 px-4 text-sm font-semibold text-[#edbd75] focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">{favorite ? 'Remover da minha lista' : 'Adicionar à minha lista'}</button>
        <MovieInformation movie={movie} />
      </div>
    </dialog>
  )
}
