import { useEffect, useState } from 'react'
import type { SharedList } from '../types/shared-list.ts'
import { decodeSharedList } from '../utils/share-codec.ts'

export function useSharedList(token: string) {
  const [data,setData] = useState<SharedList | null>(null)
  const [error,setError] = useState<string | null>(null)
  const [loading,setLoading] = useState(true)
  useEffect(() => {
    let active = true
    setData(null);setError(null);setLoading(true)
    decodeSharedList(token).then(value => {
      if (active) setData(value)
    }).catch(() => {
      if (active) setError('Não foi possível abrir esta lista. O link pode estar incompleto, inválido ou seu navegador pode não ser compatível.')
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  },[token])
  return {data,error,loading}
}
