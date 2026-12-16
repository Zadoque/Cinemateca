export default function Footer() {
  return (
    <footer className="mt-10 border-t border-white/10 bg-[#15181f] px-4 py-7 text-sm leading-relaxed text-stone-400">
      <div className="mx-auto max-w-7xl space-y-2 sm:px-2 lg:px-4">
        <p className="font-semibold text-stone-200">Cinemateca · Cinema aberto</p>
        <p>Fontes: <a className="text-[#edbd75] underline" href="https://commons.wikimedia.org/">Wikimedia Commons</a>, <a className="text-[#edbd75] underline" href="https://www.wikidata.org/">Wikidata</a> e canais oficiais de produtoras e distribuidoras no YouTube.</p>
        <p>Metadados e capas: <a className="text-[#edbd75] underline" href="https://www.themoviedb.org/">TMDB</a>. This product uses the TMDB API but is not endorsed or certified by TMDB.</p>
        <p>A Cinemateca não hospeda arquivos audiovisuais. Cada fonte externa controla a disponibilidade e reprodução.</p>
      </div>
    </footer>
  )
}
