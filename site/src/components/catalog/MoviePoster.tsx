import { useState } from 'react'
import type { MovieProps } from '../../types/component-props.ts'
import { safePoster } from '../../utils/media-urls.ts'
export default function MoviePoster({ movie }: MovieProps) {
  const primary = safePoster(movie.poster)
  const fallback = safePoster(movie.poster_fallback)
  const [stage, setStage] = useState(0)
  const current = stage === 0 ? (primary ?? fallback) : stage === 1 && primary !== fallback ? fallback : null
  return current ? (
    <img src={current} alt="" loading="lazy" decoding="async" onError={() => setStage(value => value+1)} className="h-full w-full object-cover" />
  ) : (
    <span className="flex h-full items-center justify-center bg-[#28252b] p-3 text-center text-base font-bold break-words text-[#edbd75]">{movie.title}</span>
  )
}
