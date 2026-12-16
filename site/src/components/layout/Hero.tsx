import type { HeroProps } from '../../types/component-props.ts'
import { formatCount } from '../../utils/movie-display.ts'
export default function Hero({ count, onExplore, onRandom, canRandom }: HeroProps) {
  return (
    <section className="rounded-2xl border border-white/10 bg-linear-to-br from-[#292521] via-[#1b1e25] to-[#13161d] px-5 py-7 sm:px-8 sm:py-10 lg:px-12">
      <p className="mb-3 text-xs font-semibold tracking-[.18em] text-[#edbd75] uppercase">Cinema para descobrir</p>
      <h1 className="max-w-3xl text-4xl leading-[1.08] font-black tracking-tight sm:text-5xl lg:text-6xl">Seu próximo filme está aqui.</h1>
      <p className="mt-4 max-w-2xl text-sm leading-relaxed text-stone-300 sm:text-base">Filmes completos de fontes oficiais, gratuitos, com áudio ou legenda em português ou espanhol.</p>
      <p className="mt-4 text-sm font-semibold text-[#edbd75]">{count > 0 ? formatCount(count) + ' filmes no catálogo' : 'Uma coleção de cinema aberto'}</p>
      <div className="mt-5 grid gap-2 sm:flex">
        <button type="button" onClick={onExplore} className="min-h-12 rounded-xl bg-[#edbd75] px-5 font-bold text-[#181b22] pointer-fine:hover:bg-[#f6d29c] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Explorar filmes</button>
        <button type="button" disabled={!canRandom} onClick={onRandom} className="min-h-12 rounded-xl border border-white/20 px-5 font-semibold pointer-fine:hover:bg-white/10 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Surpreenda-me</button>
      </div>
    </section>
  )
}
