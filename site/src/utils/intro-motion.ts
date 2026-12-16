import type { IntroRect } from '../types/intro-animation.ts'

export const INTRO_TIMING = {
  pause: 260,
  play: 180,
  loading: 380,
  letter: 330,
  stagger: 62,
  hold: 100,
  dock: 850,
} as const

// FLIP geometry: the animated element has a top-left transform origin.
export function dockTransform(from: IntroRect, to: IntroRect) {
  if (from.width <= 0 || from.height <= 0 || to.width <= 0 || to.height <= 0) return null
  const x = to.left - from.left
  const y = to.top - from.top
  return 'translate(' + x + 'px, ' + y + 'px) scale(' + to.width/from.width + ', ' + to.height/from.height + ')'
}
