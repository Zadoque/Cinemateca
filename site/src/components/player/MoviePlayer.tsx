import type { MovieProps } from '../../types/component-props.ts'
import { canPlay, embedUrl } from '../../utils/source-policy.ts'
import BrowserHelp from './BrowserHelp.tsx'
import PlayerCredits from './PlayerCredits.tsx'
export default function MoviePlayer({ movie }: MovieProps) {
  const source = movie.source
  if (!source || !canPlay(movie)) return null
  const url = embedUrl(source)
  return (
    <section aria-label="Reprodução do filme" className="space-y-2">
      <h3 className="text-lg font-bold">Assistir na Cinemateca</h3>
      {source.type === 'commons' ? (
        <video src={source.media_url} controls preload="metadata" playsInline aria-label={'Reprodução de '+movie.title}
          className="aspect-video w-full rounded-lg bg-black object-contain" />
      ) : url && (
        <iframe src={url} title={'Reprodução de '+movie.title} allow="fullscreen; encrypted-media; picture-in-picture"
          allowFullScreen referrerPolicy="strict-origin-when-cross-origin" className="aspect-video w-full rounded-lg border-0 bg-black" />
      )}
      {source.type === 'youtube' && <BrowserHelp />}
      <PlayerCredits source={source} />
    </section>
  )
}
