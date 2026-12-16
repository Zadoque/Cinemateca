# Cinemateca — coleção de férias

Catálogo independente de filmes, sem servidor de aplicação. Meta: 2.500 títulos distintos com metadados e opções autorizadas de reprodução. Nenhuma obra audiovisual ou link de terceiros sem autorização é publicado.

## Executar

```bash
python3 -m http.server 8080 --directory site
```

Abra http://localhost:8080.

## Enriquecimento

Configure `TMDB_READ_TOKEN` localmente, sem versionar a credencial. Execute `python3 pipeline/catalog.py enrich --limit 25 --workers 4`. Revise correspondências ambíguas. Os provedores informados por TMDB/JustWatch não equivalem a reprodução verificada. Respeite as condições de atribuição do TMDB.

## Testes

`python3 -m unittest discover -s tests` e `npm test`.

## Publicação

Diretório estático `site/`. GitHub Pages: configurar deploy por GitHub Actions ou Vercel com saída `site`.

## Pendências

Enriquecer metadados, revisar homônimos, expandir catálogo, validar fontes autorizadas e testar interface em navegador. Não publicar tokens nem PDFs brutos.
