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
  const [whatsappFallback,setWhatsappFallback] = useState('')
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
    setWhatsappFallback('')
    let tab: Window | null = null
    try {
      // Reserve the new tab during the click, before async compression.
      if (action === 'whatsapp') {
        try {
          tab = window.open('about:blank','_blank')
          if (tab) tab.opener = null
        } catch { tab?.close(); tab = null }
      }
      const token = await encodeSharedList(sender,favorites)
      const url = sharedListUrl(window.location.origin,token)
      saveShareName(sender)
      setName(sender)
      setLink(url)
      setMode(null)
      if (action === 'whatsapp') {
        const destination = whatsappShareUrl(sender,url)
        if (tab && !tab.closed) {
          try { tab.location.replace(destination) }
          catch { tab.close(); setWhatsappFallback(destination) }
        } else setWhatsappFallback(destination)
      } else {
        try {
          await navigator.clipboard.writeText(url)
          setNotice('Link copiado.')
        } catch { setNotice('Selecione e copie o link abaixo.') }
      }
    } catch (cause) {
      tab?.close()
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
    setWhatsappFallback('')
    if (!favorites.size || running.current) return
    if (name && name.length <= MAX_SHARE_NAME) void share(name,action)
    else setMode(action)
  }
  function editName() { setError(null); setMode('whatsapp') }
  function close() { if (!running.current) { setMode(null); setError(null) } }
  return { name,mode,busy,error,link,notice,whatsappFallback,begin,editName,close,submit:(value:string) => { if (mode) void share(value,mode) } }
}
