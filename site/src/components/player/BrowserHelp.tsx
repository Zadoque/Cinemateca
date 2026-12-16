import { useBrowserHelp } from '../../hooks/use-browser-help.ts'
export default function BrowserHelp() {
  const { recommendation, dismiss } = useBrowserHelp()
  if (!recommendation) return null
  return (
    <aside aria-label="Opções do navegador" className="mt-3 rounded-xl border border-[#edbd75]/30 bg-[#25231f] p-3">
      <h4 className="text-sm font-bold">Quer reduzir anúncios e interrupções?</h4>
      <p className="mt-1 text-xs leading-relaxed text-stone-300">{recommendation.detail ? recommendation.detail+' ' : ''}Instalação opcional. Não há garantia de reprodução sem anúncios; o provedor controla o player.</p>
      <div className="mt-3 grid gap-2 sm:flex sm:flex-wrap">
        <a href={recommendation.url} target="_blank" rel="noopener noreferrer" className="flex min-h-11 items-center justify-center rounded-lg bg-[#edbd75] px-3 text-center text-sm font-bold text-[#181b22] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Instalar {recommendation.label}</a>
        <button type="button" onClick={dismiss} className="min-h-11 rounded-lg border border-white/20 px-3 text-sm focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Não mostrar novamente</button>
      </div>
    </aside>
  )
}
