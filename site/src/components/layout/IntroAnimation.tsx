import { useIntroAnimation } from '../../hooks/use-intro-animation.ts'

export default function IntroAnimation() {
  const stage = useIntroAnimation()
  if (stage === 'done') return null
  const entered = stage !== 'initial'
  return (
    <div aria-hidden="true" className={'pointer-events-none fixed inset-0 z-50 grid place-items-center bg-[#101217] motion-safe:transition-opacity motion-safe:duration-300 motion-safe:ease-out ' + (stage === 'leaving' ? 'opacity-0' : 'opacity-100')}>
      <div className="flex flex-col items-center gap-5 px-6">
        <img src="/logo.svg" alt="" width="96" height="96"
          className={'h-24 w-24 motion-safe:transition-[scale,opacity] motion-safe:duration-500 motion-safe:ease-out sm:h-32 sm:w-32 ' + (entered ? 'scale-100 opacity-100' : 'scale-75 opacity-0')} />
        <p className={'text-center text-4xl font-black tracking-tight text-[#edbd75] motion-safe:transition-[translate,opacity] motion-safe:delay-100 motion-safe:duration-500 motion-safe:ease-out sm:text-6xl ' + (entered ? 'translate-y-0 opacity-100' : 'translate-y-3 opacity-0')}>Cinemateca</p>
      </div>
    </div>
  )
}
