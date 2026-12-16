# Cinemateca — cinema aberto

Catálogo de filmes completos com reprodução integrada lançados a partir de 1965 (inclusive) e com duração mínima de 40 minutos. Ano desconhecido e relançamentos de obras originalmente anteriores a 1965 são excluídos. Duração desconhecida é excluída; na importação do Commons, o mínimo é de 2.400 segundos reais, antes de arredondar. Apenas obras com fonte de reprodução identificada e licença aberta/domínio público ou disponibilização autorizada. O catálogo anterior baseado em títulos comerciais foi substituído. Nenhum vídeo é armazenado na Vercel.

## Local
`npm install` e `npm run dev` (Node.js 22.12+). `npm run build` gera `dist/` para deploy.

## Acervo
- Blender Foundation: filmes abertos, créditos por obra.
- Wikimedia Commons: vídeo nativo HTML5, fonte e licença por obra.
- Wikidata: dados abertos CC0. O importador usa vídeos marcados explicitamente como filme completo (P3831/Q89347362), verifica os metadados do arquivo e compara a duração quando disponível. Não importa trailers, links comerciais de terceiros nem entradas sem fonte.

`python pipeline/open_catalog.py` atualiza os dois manifestos. A ação **Expand open film catalog** executa a mesma pipeline; falhas preservam o catálogo anterior. Nenhuma chave TMDB/Drive é necessária para a expansão aberta.

## Deploy
Vercel (integração Git com main). 

## Testes
`python -m unittest discover -s tests`, `npm test`, `npm run architecture` e `npm run build`. Os testes verificam a consistência do catálogo e o contrato do player; não certificam reprodução real individual. O diagnóstico legado do PDF permanece apenas como ferramenta local, não alimenta o acervo público.

## Canais oficiais de filmes

`pipeline/official_catalog.py` utiliza o catálogo oficial Filmelier TV e canais de distribuidoras/estúdios selecionados. A lista de candidatos tem evidência de publicação por título; somente candidatos com oEmbed do canal esperado ou `videos.list` público, incorporável e não bloqueado no Brasil são promovidos pela expansão automática. As sementes vinculadas diretamente a publicações oficiais têm status de reprodução ainda não testado. O player respeita anúncios, restrições geográficas e remoções. O YouTube Data API v3 usa `YOUTUBE_API_KEY` se existir, ou tenta a chave Google já configurada. Se a API não estiver habilitada, o fluxo registra isso e usa oEmbed para candidatos conhecidos, sem expor chaves. TMDB_READ_TOKEN é utilizado para cruzamento exato de título, ano e duração. Esta etapa não confirma avanço do vídeo no navegador. O catálogo permanece limitado a filmes de 1965 em diante e 40 minutos ou mais. Dados TMDB: This product uses the TMDB API but is not endorsed or certified by TMDB.

## Metadados e deploy

O enriquecimento `pipeline/tmdb_metadata.py` utiliza `TMDB_READ_TOKEN` para todos os filmes publicados, preservando IDs, fontes e duração do vídeo. A ação Expand film catalog executa essa etapa antes de gravar os manifestos. A miniatura original é fallback. Para garantir publicação automática de commits do bot, configure um Deploy Hook de main na Vercel como secret `VERCEL_DEPLOY_HOOK` no GitHub; o workflow o chama após a atualização. Sem hook, pode ser necessário um deploy manual.

### Disponibilidade no Brasil

O oEmbed não garante acesso regional. Novos títulos do YouTube só entram no catálogo após validação pelo YouTube Data API (`status.embeddable`, duração, canal e `contentDetails.regionRestriction` para BR). Títulos já existentes sem essa validação são explicitamente sinalizados como `UNVERIFIED_BR`, não como reprodução confirmada. Vídeos com bloqueio confirmado pelo usuário são excluídos e registrados em `pipeline/blocked-videos.json` para impedir a reimportação. A API também não substitui o teste de reprodução efetiva.

## Expansão em escala

141 fontes candidatas adicionais em pipeline/channel-candidates.json. Diretórios de descoberta não são prova de licença: é necessário resolver a identidade do canal e encontrar sinal de titularidade/licenciamento na descrição atual do próprio canal. Fontes sem confirmação permanecem em revisão. Resolução via IDs/handles e até 45 buscas de canais por execução (100 unidades por busca); estado persistido no relatório para distribuir as buscas em execuções posteriores. Até seis páginas de uploads por fonte nova, consulta de vídeos em lotes e rodízio de candidatos entre canais. TMDB: cliente único por processo, máximo de 3 requisições/s, 3.600 tentativas por execução, cache SQLite compartilhado entre as etapas, TTL de 7 dias, Retry-After e recuo exponencial. O cache não contém credenciais. Atingido o orçamento, mantém resultados já obtidos e adia metadados. A reprodução real continua não certificada pela API.

## Idiomas e progresso

Filtro por português/espanhol, áudio ou legenda declarada. O campo `languages` pertence à versão do vídeo, não ao idioma original TMDB nem ao idioma do título/descrição. `snippet.defaultAudioLanguage` indica áudio padrão declarado pela API; declarações explícitas do distribuidor são marcadas separadamente. A presença de captions não comprova idioma. Vídeos sem evidência continuam como idioma desconhecido. A descoberta prioriza PT/ES, usa busca TMDB em es-MX/es-ES quando necessário, evita repetir títulos já revalidados e imprime progresso de cruzamento a cada 25 candidatos ou aproximadamente 15 segundos entre candidatos. A taxa máxima TMDB permanece em 3/s. O workflow rebasa atualizações de dados antes de enviar, evitando perder resultados caso haja mudanças não conflitantes na main.

## Fila de retentativas TMDB

As tarefas de identificação/enriquecimento usam FIFO para a primeira passagem e min-heap por instante elegível para retentativas. Cada chamada HTTP faz uma tentativa por vez; falhas transitórias voltam à fila, sem bloquear os demais candidatos. Cinco tentativas reais por chave (uma inicial e quatro retentativas), contabilizadas no SQLite entre etapas da mesma execução; falhas definitivas HTTP 4xx, exceto 408/429, são rejeitadas imediatamente (401/403 interrompem por configuração). HTTP 429 impõe cooldown global persistido; nenhum novo acesso de rede ocorre antes do Retry-After, mas acertos de cache continuam. Ao esvaziar a fila pronta, a espera acumulada pela fila de retentativas é limitada a 30 segundos por etapa; demais tarefas ficam DEFERRED, sem serem marcadas como BAD_RESPONSE prematuramente. Orçamento total 2.400 tentativas, até 1.800 na descoberta, reservando até 600 para capas e demais metadados. Resultados negativos da descoberta ficam registrados por sete dias, e as próximas execuções reconsideram pendências. Limite de rede continua 3/s e timeout de solicitação 10 segundos. Relatórios incluem contagem de concluídos, retentativas, falhas definitivas e adiamentos.

### Controle adaptativo (substitui limites anteriores)

TMDB inicia a 20 req/s e aumenta 2 req/s após 10 s de operação sem novo 429, até 30 req/s. HTTP 429 reduz a taxa pela metade e respeita o cooldown global. O lock protege apenas slots de início, orçamento e SQLite; a rede fica fora do lock. Até 16 tarefas concorrentes, fila FIFO/min-heap e cache preservados. Orçamento de 10.000 tentativas por execução, com teto de 8.000 na descoberta. Checkout da main no início do job para preservar dados publicados por execução anterior. A taxa real depende de latência, cache e erros; não é garantida.

## Política de idioma (obrigatória)

O catálogo público admite somente versões com áudio ou legenda documentados em português ou espanhol. Outros idiomas sem faixa PT/ES e idioma desconhecido são excluídos; os registros desconhecidos do catálogo anterior ficam em `pipeline/language-review.json` para revalidação. A descoberta filtra idioma antes da identificação TMDB, mantém os critérios de ano, duração, direitos e região BR, e deduplica por ID TMDB e título original/ano. O idioma de título ou sinopse não é prova de áudio. Novas fontes PT/ES recebem prioridade na resolução. O Wikimedia Commons sem evidência de faixa elegível não é publicado.

### Pesquisa direcionada PT/ES

Adicionadas 36 fontes candidatas e corrigidos 3 registros existentes com endereços pesquisados. Prioridade para IDs/handles diretos, evitando consumir cota de busca em nomes antes de resolver fontes identificadas. Fontes especializadas podem escanear até 1.500 uploads; os demais candidatos continuam limitados a 300. A lista não representa aprovação automática: identidade e sinais de distribuição/licenciamento no canal continuam obrigatórios. Declarações em espanhol e português, inclusive Unicode estilizado, são reconhecidas. Evidência de idioma permanece por vídeo.

### Expansão ibero-americana — fontes e prospectos

22 novos candidatos a canais e 5 correções de handles/IDs. Mais 241 organizações identificadas nominalmente em associações e diretórios de cinema, separadas em pipeline/organization-prospects.json. Essas organizações NÃO são canais confirmados; resolução por nome exato e sinal de direitos continua obrigatória. UCM.ONE/CiNENET e CINDIE possuem evidências institucionais específicas e identificadores pesquisados. Consultas YouTube têm cadência de no máximo 2,5/s, buscas por nome no máximo uma a cada dois segundos e 20 por execução, interrompidas em caso de HTTP 429. A descoberta preserva os canais já resolvidos. As regras de idioma, região, duração, data e deduplicação não mudaram.

### Limpeza por produtividade

Arquivadas 13 fontes efetivamente escaneadas na execução 49711569227 que não possuem nenhum filme retido no catálogo de 569 títulos, correspondentes a 5524 uploads escaneados naquele lote. O arquivo pipeline/archived-channels.json mantém a evidência para eventual reativação; não é carregado no importador. Não se presume improdutividade definitiva: uma fonte pode conter duplicatas, vídeos sem idioma identificado ou títulos rejeitados. Candidatos ainda não escaneados, incluindo erros de API, permanecem ativos. Adicionados 19 canais candidatos e promovidos 1 prospectos institucionais, com prioridade para distribuição PT/ES. A descoberta continua sujeita aos critérios de identidade, direitos, região, idioma e duração.

## Front-end — organização técnica

React, TypeScript estrito, Vite e Tailwind CSS 4 compilado localmente. Referência: convenções do [RepMax](https://github.com/Zadoque/Rep_Max_POODEV). Componentes PascalCase em `site/src/components/`, páginas em `pages/`, hooks, serviços, tipos e utilitários em diretórios próprios, nomes kebab-case para .ts. Nenhum TSX pode exceder 200 linhas ou declarar tipos/interfaces, nem usar estilo inline. Contratos ficam em `types/`. O CSS contém apenas as diretivas do Tailwind. O CI verifica essas regras por AST e executa a compilação.

O build copia apenas catalog.json e playable.json de site/data para dist/data sem alterar os dados de origem. O pipeline Python continua independente. A lista local de favoritos mantém a chave anterior. Logo SVG própria é usada como favicon e marca. O diálogo do filme exibe título, sinopse, player, créditos, ficha técnica e idiomas nessa ordem. A recomendação de extensões é opcional, não modifica o iframe e preserva a preferência de ocultação.

### Compartilhamento de favoritos

Em Minha lista, Compartilhar no WhatsApp solicita o nome na primeira utilização e o mantém localmente; também é possível copiar o link ou alterar o nome. O link `/#lista=v1_...` contém o nome e IDs de todos os favoritos, independentemente dos filtros. O formato v1 é JSON compacto `[nome,ids]` codificado em UTF-8, comprimido com Deflate (zlib, para compatibilidade entre navegadores) e convertido em Base64URL sem padding. O fragmento não é enviado ao servidor; não há banco adicional. O conteúdo não é criptografado nem autenticado: qualquer pessoa com o link pode ler ou modificar a lista. A página recebida resolve os IDs contra o catálogo atual, informa indisponíveis e não importa favoritos automaticamente. Limites de nome, quantidade, token e tamanho descomprimido evitam abuso e falhas com URLs excessivas. Navegadores sem suporte à compressão nativa exibem erro, sem truncamento silencioso.

## Google Drive — fontes independentes em revisão

O inventário `pipeline/drive-source-candidates.json` registra as 33 fontes A/B do levantamento Gemini de 16/12/2026; as 67 fontes C/D/E não são consultadas nem importadas. A classificação do relatório não equivale a licença. `pipeline/drive_catalog.py` consulta exclusivamente metadados públicos pela API Drive (nenhum download, mídia ou credencial de usuário), lista até 300 itens por pasta sem recursão e registra `site/data/drive-report.json`. A API pode negar listagem de pastas sem OAuth; não se contorna a restrição. Somente arquivos de vídeo com duração real de pelo menos 2.400 s são candidatos.

A publicação exige revisão por arquivo em `pipeline/drive-reviews.json`: status APPROVED, titularidade/licença, fonte documental HTTPS, autorização de incorporação, comprovação de idioma PT/ES da versão, ano original >=1965, confirmação manual de player no Brasil, créditos, duração esperada e MD5 da versão analisada. Campos documentais (`rights_evidence`, `language_evidence`, `embed_evidence`, `region_evidence` e respectivas notas) são evidência revisada, não inferência automática. `full_film`, `embed_authorized` e `player_verified_br` devem ser true. Uma troca de arquivo exige nova revisão. A checagem da API não comprova reprodução efetiva. A primeira revisão, IFTM, permanece PENDING: autoria, ano e 75 minutos documentados; falta comprovação suficiente de idioma da versão e condições de incorporação. As demais fontes são candidatas sem revisão individual.

O workflow Expand film catalog executa o importador antes do enriquecimento TMDB e testes, preserva fontes não gerenciadas e deduplica Drive pelo ID TMDB e título/ano normalizado. Registros Drive gerenciados sem revalidação suficiente saem do catálogo (fail closed); outras fontes não são removidas. O player existente usa /preview oficial, sem armazenar vídeo. Relatórios não publicam IDs de arquivos não aprovados; o inventário de pesquisa não é copiado para o site. Execute testes com `python -m unittest discover -s tests`.

## Expansão multiplataforma (Vimeo e Internet Archive)

Inventário de 75 fontes alternativas em `pipeline/alternative-source-candidates.json`, incluindo acervos institucionais, produtores e plataformas próprias. Cada entrada tem endereço, evidência, idioma potencial e restrições. Não é lista de fontes licenciadas para incorporação. Fontes destinadas apenas à consulta de catálogo, assinatura, login ou restrição explícita são excluídas do inventário e rejeitadas pela pipeline. Não se extraem streams protegidos. Prioridade PT/ES; acervos internacionais com idioma desconhecido só servem a descoberta. Não são contados como filmes publicados.

`alternative_catalog.py` consulta somente metadados e HTML de páginas previamente pesquisadas, sem baixar vídeo, com 8 conexões, limite de 2 MB por resposta, sem crawling recursivo. Extrai apenas IDs de Vimeo e Internet Archive; descobre itens em coleções Archive por consulta limitada a 50 resultados. O relatório detalhado fica no artefato do CI, a contagem fica em site/data/alternative-report.json. Nenhum item descoberto é automaticamente aprovado. Onze obras com evidência específica estão em `alternative-film-reviews.json`, três com licença aberta e distribuição mundial documentada, oito pendentes. As fontes candidatas não aparecem no catálogo público; somente filmes que passam pelos critérios são publicados. Vimeo: oEmbed confirma ID, produtor, iframe oficial e duração; Archive: metadados públicos, licença compatível e um único vídeo original com duração coerente. Licença declarada pelo uploader não basta: exige fonte independente de autorização. Conteúdo não comercial respeita condição NC; não hospedar arquivos nem monetizar sua exibição. Validação BR de reprodução no navegador não é garantida: fontes abertas com autorização mundial estão marcadas OPEN_RELEASE_BR_PLAYBACK_UNVERIFIED, não API_AVAILABLE_BR. Se houver bloqueio, remoção ou alteração de direitos, excluir a fonte. Os demais modelos de publicação permanecem bloqueados. O enriquecimento TMDB deduplica fontes alternativas por ID canônico e título/ano. O player só monta URLs oficiais por ID validado, nunca HTML externo. Nenhuma mudança na política de idioma, duração ou ano.
