# Cinemateca — coleção de férias

Catálogo pessoal estático com busca de títulos, elenco, temas, gênero, década, nota, duração e opções de streaming. Não hospeda filmes. A meta é 2.500 registros, não 2.500 reproduções confirmadas.

## Local
`python3 -m http.server 8080 --directory site`
Abra http://localhost:8080.

## Dados e ações
Secrets: TMDB_READ_TOKEN, GOOGLE_DRIVE_API_KEY (opcional). Execute **Enrich movie catalog** em Actions; o fluxo resolve títulos do PDF, deduplica por TMDB ID, tenta preencher a meta priorizando opções grátis/anúncios no Brasil e completa os metadados. Títulos ambíguos permanecem em revisão. Erros interrompem publicação automática e preservam o artefato para diagnóstico. Provedores são informações TMDB/JustWatch, não garantia de reprodução ou gratuidade. O arquivo pipeline/authorized-sources.json começa vazio; somente fontes com documentação de autorização devem ser inseridas. A validação de Drive confirma metadados, não reprodução.

## Deploy
Settings → Pages → Source → GitHub Actions. Após o enriquecimento, execute **Deploy Cinemateca**. A página será publicada pelo GitHub Pages.

## Testes
`python -m unittest discover -s tests` e `npm test`.

## Créditos
TMDB e JustWatch. This product uses the TMDB API but is not endorsed or certified by TMDB. Não versionar chaves ou PDF bruto.
