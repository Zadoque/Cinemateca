import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
test('WhatsApp reserves a separate tab before async compression and keeps a safe fallback',()=>{
  const hook=readFileSync('site/src/hooks/use-share-list.ts','utf8')
  assert.ok(hook.indexOf("window.open('about:blank','_blank')")<hook.indexOf('await encodeSharedList'))
  assert.match(hook,/tab\.opener = null/)
  assert.match(hook,/tab\.location\.replace\(destination\)/)
  assert.doesNotMatch(hook,/window\.location\.assign/)
  const component=readFileSync('site/src/components/catalog/ShareList.tsx','utf8')
  assert.match(component,/href=\{share\.whatsappFallback\} target="_blank" rel="noopener noreferrer"/)
})
