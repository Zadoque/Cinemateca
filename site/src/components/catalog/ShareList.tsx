import type { ShareListProps } from '../../types/shared-list.ts'
import { useShareList } from '../../hooks/use-share-list.ts'
import ShareNameDialog from './ShareNameDialog.tsx'

export default function ShareList({ favorites }: ShareListProps) {
  const share = useShareList(favorites)
  return (
    <section aria-label="Compartilhamento da minha lista" className="space-y-3 rounded-xl border border-white/10 bg-[#171a22] p-4">
      <p className="text-sm text-stone-300">Envie sua lista completa, independentemente dos filtros ativos.</p>
      <div className="grid gap-2 sm:flex sm:flex-wrap">
        <button type="button" disabled={!favorites.size || share.busy} onClick={() => share.begin('whatsapp')}
          className="inline-flex min-h-12 items-center justify-center gap-2 rounded-lg bg-[#edbd75] px-4 text-sm font-bold text-[#181b22] disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="size-5"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.5 6.8-4m-6.8 7 6.8 4"/></svg>
          {share.busy?'Preparando…':'Compartilhar no WhatsApp'}
        </button>
        <button type="button" disabled={!favorites.size || share.busy} onClick={() => share.begin('copy')}
          className="min-h-12 rounded-lg border border-[#edbd75]/50 px-4 text-sm font-semibold text-[#edbd75] disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Copiar link</button>
        {share.name && <button type="button" disabled={!favorites.size || share.busy} onClick={share.editName}
          className="min-h-11 rounded-lg px-3 text-sm text-stone-300 underline disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-[#edbd75] motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Alterar nome</button>}
      </div>
      {!favorites.size && <p className="text-xs text-stone-400">Adicione pelo menos um filme para compartilhar.</p>}
      {!share.mode && share.error && <p role="alert" className="text-sm text-amber-200">{share.error}</p>}
      {share.whatsappFallback && <p role="status" className="text-sm text-stone-300">A nova aba não foi aberta automaticamente. <a href={share.whatsappFallback} target="_blank" rel="noopener noreferrer" className="font-semibold text-[#edbd75] underline">Abrir WhatsApp em outra aba</a></p>}
      {share.notice && <p role="status" className="text-sm text-[#edbd75]">{share.notice}</p>}
      {share.link && <label className="grid gap-2 text-xs text-stone-400">Link gerado
        <input readOnly value={share.link} onFocus={event => event.currentTarget.select()} className="min-h-11 w-full rounded-lg border border-white/15 bg-[#101217] px-3 text-base text-stone-100" />
      </label>}
      {share.mode && <ShareNameDialog mode={share.mode} busy={share.busy} error={share.error} onSubmit={share.submit} onClose={share.close} />}
    </section>
  )
}
