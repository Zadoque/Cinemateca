import type { PlayerCreditsProps } from '../../types/component-props.ts'
import { safeHttps } from '../../utils/media-urls.ts'
export default function PlayerCredits({ source }: PlayerCreditsProps) {
  const evidence = safeHttps(source.rights_evidence)
  return (
    <div className="space-y-2 pt-3 text-xs leading-relaxed text-stone-400">
      <p>{source.credit} — {source.license}. Reprodução fornecida pela fonte externa.</p>
      {evidence && <a href={evidence} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center text-[#edbd75] underline">Fonte oficial e direitos</a>}
      {source.type === 'youtube' && source.region_status !== 'API_AVAILABLE_BR' && <p className="text-amber-200">Disponibilidade no Brasil ainda não confirmada. O YouTube pode restringir este vídeo por região.</p>}
      {source.type === 'youtube' && <p><a href={'https://www.youtube.com/watch?v='+source.video_id} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center text-[#edbd75] underline">Abrir na fonte oficial se o player estiver indisponível</a></p>}
    </div>
  )
}
