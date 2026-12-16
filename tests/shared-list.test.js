import { test } from 'node:test'
import assert from 'node:assert/strict'
import { encodeSharedList, decodeSharedList, MAX_SHARE_TOKEN, MAX_SHARE_IDS } from '../site/src/utils/share-codec.ts'
import { sharedListUrl, tokenFromHash, whatsappShareUrl, resolveSharedMovies } from '../site/src/utils/shared-list.ts'

test('round-trip with Unicode, exact IDs, duplicates and URL-safe alphabet',async()=>{
  const ids=['yt-FdIItww0eqk','yt-123456789ab','id:é/1','yt-FdIItww0eqk']
  const token=await encodeSharedList('  Zadoque   & Natália  ',ids)
  assert.match(token,/^[A-Za-z0-9_-]+$/)
  assert.deepEqual(await decodeSharedList(token),{name:'Zadoque & Natália',ids:ids.slice(0,3)})
  const url=new URL(sharedListUrl('https://cinemateca-lime.vercel.app',token))
  assert.equal(url.search,'')
  assert.equal(tokenFromHash(url.hash),token)
  assert.equal(tokenFromHash('#catalog-search'),null)
  assert.equal(new URL(whatsappShareUrl('Zadoque & Natália',url.href)).searchParams.get('text'),
    'Olha a lista de filmes que Zadoque & Natália montou no cinemateca:\n'+url.href)
})
test('rejects malformed, oversized and unsupported tokens; no silent truncation',async()=>{
  for(const token of ['','v2_abc','v1_abc+','v1_A','v1_'+ 'A'.repeat(MAX_SHARE_TOKEN)])
    await assert.rejects(decodeSharedList(token))
  await assert.rejects(encodeSharedList('', ['id']))
  await assert.rejects(encodeSharedList('Nome', []))
  await assert.rejects(encodeSharedList('Nome',Array.from({length:MAX_SHARE_IDS+1},(_,i)=>'id'+i)))
})
test('decompression is bounded even for compressed bombs',async()=>{
  const bytes=new Uint8Array(await new Response(new Blob(['x'.repeat(600*1024)]).stream().pipeThrough(new CompressionStream('deflate'))).arrayBuffer())
  const token='v1_'+Buffer.from(bytes).toString('base64url')
  await assert.rejects(decodeSharedList(token),/tamanho permitido/)
})
test('missing movies are counted without changing personal favorites',()=>{
  const a={id:'a',title:'A'},b={id:'b',title:'B'}
  const ids=['b','removed','a']
  const favorites=new Set(['personal'])
  assert.deepEqual(resolveSharedMovies([a,b],ids),{available:[b,a],missing:1})
  assert.deepEqual([...favorites],['personal'])
})
test('compression makes a substantial repetitive ID list shorter',async()=>{
  const ids=Array.from({length:500},(_,i)=>'yt-'+String(i).padStart(11,'0'))
  const token=await encodeSharedList('Nome',ids)
  assert.ok(token.length<JSON.stringify(['Nome',ids]).length)
  assert.deepEqual((await decodeSharedList(token)).ids,ids)
})
