import { useIntroAnimation } from '../../hooks/use-intro-animation.ts'
import IntroLogo from './IntroLogo.tsx'

export default function IntroAnimation() {
  const { active, ref } = useIntroAnimation()
  if (!active) return null
  return (
    <div ref={ref} aria-hidden="true" className="pointer-events-none fixed inset-0 z-50 grid place-items-center overflow-hidden">
      <div data-intro-background className="absolute inset-0 bg-[#101217]" />
      <div className="relative flex flex-col items-center gap-5 px-3 sm:gap-6">
        <IntroLogo />
        <div data-intro-word className="relative inline-block origin-top-left whitespace-nowrap text-[clamp(1.8rem,10vw,3.75rem)] leading-none font-black tracking-tight text-[#edbd75] [perspective:700px]">
          <span data-intro-letters className="absolute inset-0">
            {Array.from('Cinemateca').map((letter,index) => (
              <span key={index} data-intro-letter className="inline-block origin-bottom opacity-0 [text-shadow:0_2px_0_#94622b,0_5px_10px_#0008]">{letter}</span>
            ))}
          </span>
          <span data-intro-final-word className="opacity-0">Cinemateca</span>
        </div>
      </div>
    </div>
  )
}
