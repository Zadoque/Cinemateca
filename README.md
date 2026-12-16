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

## Diagnóstico do PDF em ambiente local

Instale Python 3.10+ e `pdftotext` (Poppler). Execute na raiz do clone:

```sh
python3 pipeline/import_local_pdf.py /caminho/1000-filmes-google-drive_compress.pdf --serve
```

Abra http://127.0.0.1:8765/local-preview.html. O JSON completo fica em `.local/cinemateca/data/catalogo_local.json` e o resumo sem URLs em `.local/cinemateca/data/local-summary.json`. A pasta `.local/` é ignorada pelo Git; o servidor só escuta localhost. O diagnóstico reutiliza a criação de iframe do player de produção, sem alterar os dados públicos. Opcionalmente, configure `GOOGLE_DRIVE_API_KEY` localmente e acrescente `--check` para consultas de metadados. Secrets do GitHub não ficam disponíveis no seu terminal. Não publique os arquivos de diagnóstico. O teste manual não confirma direitos autorais.

## Diagnóstico automatizado (NixOS)

`nix-shell` na raiz do clone instala Python com Selenium, Poppler, Chromium, ChromeDriver e Node. Configure a chave local e execute `python3 pipeline/test_local_catalog.py /caminho/arquivo.pdf`. Sem chave, `--offline` executa a auditoria estrutural e o teste do navegador. O relatório `.local/cinemateca/data/automated-report.json` não contém URLs nem chaves. `review-records.json` contém apenas números e motivos de revisão. A consulta é feita uma vez por ID distinto. O navegador verifica o player com fontes aprovadas, abertura/fechamento do modal e renderização dos mil registros locais. Não equivale a confirmar reprodução de cada filme. `--skip-browser` permite diagnóstico sem Chromium.

### Diagnóstico de credenciais antes do lote

`python3 pipeline/import_local_pdf.py --preflight-only` testa uma requisição contra um ID inexistente e apresenta os motivos de erro do Google com dados sensíveis removidos. `--control-id ID_DE_ARQUIVO_PROPRIO` usa um arquivo público próprio conhecido como controle positivo. HTTP 404 do ID fictício verifica a forma da requisição, não o acesso a um arquivo real. O lote é interrompido em falhas sistêmicas; o relatório diferencia registros não consultados e falhas da API. O diagnóstico de API e o smoke test do navegador são independentes.
