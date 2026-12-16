import type { MovieProps } from '../../types/component-props.ts'
import type { ProviderKind } from '../../types/movie.ts'
import { languageSummary } from '../../utils/movie-display.ts'
import { safeWhereToWatch } from '../../utils/media-urls.ts'
const providerLabels: Record<ProviderKind,string> = { free:'Gratuito',ads:'Com anúncios',flatrate:'Assinatura',rent:'Aluguel',buy:'Compra' }
export default function MovieInformation({ movie }: MovieProps) {
  const entries = [
    ['Direção',movie.directors?.join(', ')],['Roteiro',movie.writers?.join(', ')],
    ['Elenco',movie.cast?.join(', ')],['Gêneros',movie.genres?.join(', ')],
    ['Temas',movie.keywords?.join(', ')],['País',movie.countries?.join(', ')],
  ]
  const where = safeWhereToWatch(movie.where_to_watch)
  return (
    <section aria-label="Informações do filme" className="space-y-4 border-t border-white/10 pt-5">
      <h3 className="text-lg font-bold">Ficha técnica</h3>
      <dl className="grid gap-4 sm:grid-cols-2">
        {entries.filter(([,value]) => value).map(([label,value]) => <div key={label}><dt className="text-sm font-semibold text-stone-200">{label}</dt><dd className="mt-1 text-sm leading-relaxed text-stone-300">{value}</dd></div>)}
        <div className="sm:col-span-2"><dt className="text-sm font-semibold">Idioma da reprodução</dt><dd className="mt-1 text-sm text-stone-300">{languageSummary(movie)}</dd><p className="mt-1 text-xs text-stone-400">Faixas documentadas pela API ou pelo distribuidor, não testadas individualmente.</p></div>
      </dl>
      {Object.entries(providerLabels).map(([key,label]) => {
        const values = movie.providers?.[key as ProviderKind]
        return values?.length ? <p key={key} className="text-sm text-stone-300">{label}: {values.join(', ')}</p> : null
      })}
      {where && <a href={where} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center text-sm text-[#edbd75] underline">Consultar onde assistir</a>}
      <p className="text-xs text-stone-400">O vídeo é transmitido pela fonte externa; a disponibilidade depende dela.</p>
      {movie.metadata_status !== 'matched' && <p className="text-xs text-stone-400">Identificação ou metadados pendentes de revisão.</p>}
    </section>
  )
}
