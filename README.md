# Cinemateca — cinema aberto

Catálogo de filmes completos com reprodução integrada lançados a partir de 1965 (inclusive) e com duração mínima de 40 minutos. Ano desconhecido e relançamentos de obras originalmente anteriores a 1965 são excluídos. Duração desconhecida é excluída; na importação do Commons, o mínimo é de 2.400 segundos reais, antes de arredondar. Apenas obras com fonte de reprodução identificada e licença aberta/domínio público ou disponibilização autorizada. O catálogo anterior baseado em títulos comerciais foi substituído. Nenhum vídeo é armazenado na Vercel.

## Local
`python3 -m http.server 8080 --directory site`

## Acervo
- Blender Foundation: filmes abertos, créditos por obra.
- Wikimedia Commons: vídeo nativo HTML5, fonte e licença por obra.
- Wikidata: dados abertos CC0. O importador usa vídeos marcados explicitamente como filme completo (P3831/Q89347362), verifica os metadados do arquivo e compara a duração quando disponível. Não importa trailers, links comerciais de terceiros nem entradas sem fonte.

`python pipeline/open_catalog.py` atualiza os dois manifestos. A ação **Expand open film catalog** executa a mesma pipeline; falhas preservam o catálogo anterior. Nenhuma chave TMDB/Drive é necessária para a expansão aberta.

## Deploy
Vercel (integração Git com main). 

## Testes
`python -m unittest discover -s tests` e `npm test`. Os testes verificam a consistência do catálogo e o contrato do player; não certificam reprodução real individual. O diagnóstico legado do PDF permanece apenas como ferramenta local, não alimenta o acervo público.
