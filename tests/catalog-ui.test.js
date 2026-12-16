import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { filterMovies, catalogOptions, DEFAULT_FILTERS } from '../site/src/utils/movie-search.ts'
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
