import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { filterMovies, catalogOptions, DEFAULT_FILTERS, searchActors } from '../site/src/utils/movie-search.ts'
import { embedUrl } from '../site/src/utils/source-policy.ts'
import { safePoster, safeHttps } from '../site/src/utils/media-urls.ts'
const movie = {id:'x',title:'Ação',year:2001,runtime:100,languages:{audio_languages:['pt']},genres:['Drama'],rating:8}
test('accent-insensitive search, language and runtime',()=>{
  assert.deepEqual(filterMovies([movie],{...DEFAULT_FILTERS,query:'acao',language:'audio-pt',runtime:'120'}),[movie])
  assert.deepEqual(filterMovies([movie],{language:'audio-es'}),[])
  assert.deepEqual(filterMovies([movie],{runtime:'90'}),[])
  assert.equal(catalogOptions([movie]).decades[0].value,'2000')
})
test('provider origins validated',()=>{
  assert.equal(embedUrl({type:'youtube',video_id:'YE7VzlLtp-4'}),'https://www.youtube-nocookie.com/embed/YE7VzlLtp-4')
  assert.equal(embedUrl({type:'youtube',video_id:'evil.invalid'}),null)
  assert.equal(embedUrl({type:'vimeo',vimeo_id:'161511483'}),'https://player.vimeo.com/video/161511483')
  assert.equal(embedUrl({type:'archive',archive_id:'CM19042011'}),'https://archive.org/embed/CM19042011')
  assert.equal(embedUrl({type:'vimeo',vimeo_id:'12/evil'}),null)
  assert.equal(embedUrl({type:'archive',archive_id:'../evil'}),null)
  assert.equal(safePoster('https://evil.invalid/x.jpg'),null)
  assert.equal(safeHttps('javascript:alert(1)'),null)
})
test('details order remains synopsis, player, technical information',()=>{
  const content=readFileSync('site/src/components/catalog/MovieDialog.tsx','utf8')
  assert.ok(content.indexOf('Sinopse')<content.indexOf('<MoviePlayer'))
  assert.ok(content.indexOf('<MoviePlayer')<content.indexOf('<MovieInformation'))
})
test('logo is configured as favicon',()=>{
  assert.match(readFileSync('site/index.html','utf8'),/rel="icon"[^>]*logo\.svg/)
})

test('actor options are alphabetic, deduplicated and searchable without accents',()=>{
  const movies=[{...movie,id:'1',cast:['Zoe Saldaña','Ána Silva','Ana Silva']},{...movie,id:'2',cast:['Bruno Souza','Ana Silveira']}]
  const options=catalogOptions(movies).actors
  assert.deepEqual(options.map(x=>x.value),['ana silva','ana silveira','bruno souza','zoe saldana'])
  assert.deepEqual(searchActors(options,'SALDANA').map(x=>x.label),['Zoe Saldaña'])
  assert.deepEqual(filterMovies(movies,{actor:'ana silva'}).map(x=>x.id),['1'])
  assert.deepEqual(filterMovies(movies,{actor:'ana silva',query:'2001'}).map(x=>x.id),['1'])
  assert.deepEqual(filterMovies(movies,{actor:'ana silva',query:'2020'}),[])
})
test('newest release is default and reset; alphabetical sort stays available',()=>{
  const movies=[{...movie,id:'old',title:'A',year:1980},{...movie,id:'new',title:'Z',year:2025}]
  assert.equal(DEFAULT_FILTERS.sort,'year')
  assert.deepEqual(filterMovies(movies).map(x=>x.id),['new','old'])
  assert.deepEqual(filterMovies(movies,{...DEFAULT_FILTERS}).map(x=>x.id),['new','old'])
  assert.deepEqual(filterMovies(movies,{sort:'title'}).map(x=>x.id),['old','new'])
  assert.equal('availability' in DEFAULT_FILTERS,false)
  assert.equal('origin' in DEFAULT_FILTERS,false)
})
test('removed filters not shown; year search and pointer-specific animation',()=>{
  const panel=readFileSync('site/src/components/filters/FilterPanel.tsx','utf8')
  assert.doesNotMatch(panel,/label="(?:Disponibilidade|Origem)"/)
  assert.match(panel,/placeholder="[^"]*ano de lançamento"/)
  assert.match(panel,/<ActorFilter/)
  const hero=readFileSync('site/src/components/layout/Hero.tsx','utf8')
  assert.doesNotMatch(hero,/Lançados a partir de 1965/)
  assert.match(hero,/motion-safe:pointer-fine:hover:not-active:not-disabled:scale-/)
  assert.match(hero,/motion-safe:active:not-disabled:scale-/)
})
