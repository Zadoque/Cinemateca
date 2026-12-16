import { useRef, useState } from 'react'
import type { ShareMode } from '../types/shared-list.ts'
import { readShareName, saveShareName } from '../services/preferences-service.ts'
import { encodeSharedList, normalizeShareName, MAX_SHARE_NAME } from '../utils/share-codec.ts'
import { sharedListUrl, whatsappShareUrl } from '../utils/shared-list.ts'

export function useShareList(favorites: ReadonlySet<string>) {
  const [name,setName] = useState(() => normalizeShareName(readShareName()))
  const [mode,setMode] = useState<ShareMode | null>(null)
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState<string | null>(null)
  const [link,setLink] = useState('')
  const [notice,setNotice] = useState('')
  const running = useRef(false)

  async function share(input: string, action: ShareMode) {
    if (running.current) return
    const sender = normalizeShareName(input)
    if (!sender || sender.length > MAX_SHARE_NAME) {
      setError('Informe um nome de até 60 caracteres.')
      return
    }
    running.current = true
    setBusy(true)
    setError(null)
    setNotice('')
    setLink('')
    try {
      const token = await encodeSharedList(sender,favorites)
      const url = sharedListUrl(window.location.origin,token)
      saveShareName(sender)
      setName(sender)
      setLink(url)
      setMode(null)
      if (action === 'whatsapp') {
        // Same-tab navigation works even after asynchronous compression on mobile.
        window.location.assign(whatsappShareUrl(sender,url))
      } else {
        try {
          await navigator.clipboard.writeText(url)
          setNotice('Link copiado.')
        } catch { setNotice('Selecione e copie o link abaixo.') }
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Não foi possível compartilhar a lista.')
    } finally {
      running.current = false
      setBusy(false)
    }
  }
  function begin(action: ShareMode) {
    setError(null)
    setNotice('')
    setLink('')
    if (!favorites.size || running.current) return
    if (name && name.length <= MAX_SHARE_NAME) void share(name,action)
    else setMode(action)
  }
  function editName() { setError(null); setMode('whatsapp') }
  function close() { if (!running.current) { setMode(null); setError(null) } }
  return { name,mode,busy,error,link,notice,begin,editName,close,submit:(value:string) => { if (mode) void share(value,mode) } }
}
