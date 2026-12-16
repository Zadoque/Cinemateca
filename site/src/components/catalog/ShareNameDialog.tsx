import { useState } from 'react'
import type { ShareNameDialogProps } from '../../types/shared-list.ts'
import { useMovieDialog } from '../../hooks/use-movie-dialog.ts'
import { MAX_SHARE_NAME } from '../../utils/share-codec.ts'
import { readShareName } from '../../services/preferences-service.ts'

export default function ShareNameDialog({ busy,error,mode,onSubmit,onClose }: ShareNameDialogProps) {
  const [name,setName] = useState(readShareName)
  const dialog = useMovieDialog(onClose)
  return (
    <dialog ref={dialog} aria-labelledby="share-name-title"
      onCancel={event => { if (busy) event.preventDefault() }}
      className="fixed inset-0 m-auto max-h-[92dvh] w-[calc(100%-2rem)] max-w-md overflow-y-auto rounded-2xl border border-white/15 bg-[#181b22] p-5 text-stone-100 backdrop:bg-black/80 sm:p-6">
      <form className="space-y-4" onSubmit={event => {event.preventDefault();onSubmit(name)}}>
        <h2 id="share-name-title" className="text-xl font-black">Qual é o seu nome?</h2>
        <p className="text-sm leading-relaxed text-stone-300">Seu nome aparecerá na lista compartilhada e será lembrado neste navegador.</p>
        <label className="grid gap-2 text-sm font-semibold">
          Nome
          <input autoFocus required maxLength={MAX_SHARE_NAME} autoComplete="given-name" value={name}
            onChange={event => setName(event.target.value)} placeholder="Como devemos chamar você?"
            className="min-h-12 w-full rounded-lg border border-white/20 bg-[#101217] px-3 text-base focus-visible:outline-2 focus-visible:outline-[#edbd75]" />
        </label>
        {error && <p role="alert" className="text-sm text-amber-200">{error}</p>}
        <div className="grid gap-2 sm:flex sm:justify-end">
          <button type="button" disabled={busy} onClick={onClose} className="min-h-11 rounded-lg border border-white/20 px-4 text-sm font-semibold disabled:opacity-50 motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">Cancelar</button>
          <button type="submit" disabled={busy || !name.trim()} className="min-h-11 rounded-lg bg-[#edbd75] px-4 text-sm font-bold text-[#181b22] disabled:opacity-50 motion-safe:transition-[scale,background-color,border-color,color,box-shadow] motion-safe:duration-150 motion-safe:ease-out motion-safe:pointer-fine:hover:not-active:not-disabled:scale-[1.025] motion-safe:active:not-disabled:scale-[0.97]">{busy?'Preparando…':mode==='whatsapp'?'Continuar no WhatsApp':'Copiar link'}</button>
        </div>
      </form>
    </dialog>
  )
}
