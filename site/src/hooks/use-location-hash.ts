import { useEffect, useState } from 'react'
export function useLocationHash() {
  const [hash,setHash] = useState(() => window.location.hash)
  useEffect(() => {
    const update = () => setHash(window.location.hash)
    window.addEventListener('hashchange',update)
    return () => window.removeEventListener('hashchange',update)
  },[])
  return hash
}
