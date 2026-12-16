import { useLayoutEffect, useRef, useState } from 'react'
import { dockTransform, INTRO_TIMING as T } from '../utils/intro-motion.ts'

export function useIntroAnimation() {
  const ref = useRef<HTMLDivElement>(null)
  const [active, setActive] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches)

  useLayoutEffect(() => {
    const root = ref.current
    if (!active || !root) return
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    const targetLogo = document.querySelector<HTMLElement>('[data-brand-logo]')
    const targetWord = document.querySelector<HTMLElement>('[data-brand-word]')
    const logo = root.querySelector<SVGSVGElement>('[data-intro-logo]')
    const ring = root.querySelector<SVGGElement>('[data-intro-ring]')
    const pause = root.querySelector<SVGGElement>('[data-intro-pause]')
    const play = root.querySelector<SVGPathElement>('[data-intro-play]')
    const word = root.querySelector<HTMLElement>('[data-intro-word]')
    const letters = [...root.querySelectorAll<HTMLElement>('[data-intro-letter]')]
    const letterGroup = root.querySelector<HTMLElement>('[data-intro-letters]')
    const finalWord = root.querySelector<HTMLElement>('[data-intro-final-word]')
    const background = root.querySelector<HTMLElement>('[data-intro-background]')
    if (!targetLogo || !targetWord || !logo || !ring || !pause || !play || !word || !letters.length ||
      !letterGroup || !finalWord || !background || typeof logo.animate !== 'function' || media.matches) {
      setActive(false)
      return
    }
    let running = true
    let docking = false
    const animations: Animation[] = []
    const targets = [targetLogo,targetWord]
    targets.forEach(target => target.classList.add('opacity-0'))
    const restore = () => targets.forEach(target => target.classList.remove('opacity-0'))
    const finish = () => {
      if (!running) return
      running = false
      restore()
      setActive(false)
    }
    const animate = (element: Element, frames: Keyframe[], duration: number, delay = 0, easing = 'ease-out') => {
      if (!running) return Promise.reject(new Error('Intro cancelled'))
      const animation = element.animate(frames,{duration,delay,easing,fill:'forwards'})
      animations.push(animation)
      return animation.finished
    }
    const handleMotion = () => { if (media.matches) finish() }
    const handleResize = () => { if (docking) finish() }
    const skip = () => finish()
    media.addEventListener('change',handleMotion)
    window.addEventListener('resize',handleResize)
    window.addEventListener('scroll',skip,{passive:true})
    window.addEventListener('pointerdown',skip)
    window.addEventListener('keydown',skip)

    async function run() {
      // 1. Paused symbol, then crossfade into Play.
      await animate(pause!,[{opacity:1},{opacity:1}],T.pause)
      await Promise.all([
        animate(pause!,[{opacity:1},{opacity:0}],T.play),
        animate(play!,[{opacity:0},{opacity:1}],T.play),
      ])
      // 2. A short loading rotation; the ring settles into the exact brand.
      await animate(ring!,[{transform:'rotate(0deg)'},{transform:'rotate(72deg)',offset:.5},{transform:'rotate(0deg)'}],T.loading,0,'ease-in-out')
      // 3. Each letter emerges in depth, then settles on its baseline.
      await Promise.all(letters.map((letter,index) => animate(letter,[
        {opacity:0,transform:'translateY(16px) translateZ(-65px) rotateX(-80deg)'},
        {opacity:1,transform:'translateY(-2px) translateZ(6px) rotateX(8deg)',offset:.8},
        {opacity:1,transform:'translateY(0) translateZ(0) rotateX(0deg)'},
      ],T.letter,index*T.stagger)))
      await Promise.all([
        animate(letterGroup!,[{opacity:1},{opacity:0}],T.hold),
        animate(finalWord!,[{opacity:0},{opacity:1}],T.hold),
      ])
      if (!running) return
      // 4. Measure the actual responsive header, not guessed coordinates.
      docking = true
      const logoMove = dockTransform(logo!.getBoundingClientRect(),targetLogo!.getBoundingClientRect())
      const wordMove = dockTransform(word!.getBoundingClientRect(),targetWord!.getBoundingClientRect())
      if (!logoMove || !wordMove) { finish(); return }
      await Promise.all([
        animate(logo!,[{transform:'none'},{transform:logoMove}],T.dock,0,'cubic-bezier(.22,.8,.22,1)'),
        animate(word!,[{transform:'none'},{transform:wordMove}],T.dock,0,'cubic-bezier(.22,.8,.22,1)'),
        animate(background!,[{opacity:1},{opacity:0}],T.dock,0,'ease-in-out'),
      ])
      finish()
    }
    void run().catch(() => finish())
    return () => {
      running = false
      animations.forEach(animation => animation.cancel())
      restore()
      media.removeEventListener('change',handleMotion)
      window.removeEventListener('resize',handleResize)
      window.removeEventListener('scroll',skip)
      window.removeEventListener('pointerdown',skip)
      window.removeEventListener('keydown',skip)
    }
  },[active])
  return { active, ref }
}
