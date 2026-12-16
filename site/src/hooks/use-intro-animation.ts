import { useEffect, useState } from 'react'

export function useIntroAnimation() {
  const [stage, setStage] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'done' : 'initial')
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let secondFrame = 0
    const firstFrame = window.requestAnimationFrame(() => {
      secondFrame = window.requestAnimationFrame(() => setStage('visible'))
    })
    const fade = window.setTimeout(() => setStage('leaving'), 1100)
    const end = window.setTimeout(() => setStage('done'), 1500)
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    const change = () => { if (media.matches) { window.cancelAnimationFrame(firstFrame); window.cancelAnimationFrame(secondFrame); window.clearTimeout(fade); window.clearTimeout(end); setStage('done') } }
    media.addEventListener('change',change)
    return () => {
      window.cancelAnimationFrame(firstFrame)
      window.cancelAnimationFrame(secondFrame)
      window.clearTimeout(fade)
      window.clearTimeout(end)
      media.removeEventListener('change',change)
    }
  }, [])
  return stage
}
