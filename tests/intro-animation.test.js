import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dockTransform, INTRO_TIMING } from '../site/src/utils/intro-motion.ts'

test('docking lands precisely at the measured header on mobile or desktop',()=>{
  assert.equal(dockTransform({left:132,top:300,width:112,height:112},{left:16,top:12,width:44,height:44}),
    'translate(-116px, -288px) scale(0.39285714285714285, 0.39285714285714285)')
  assert.equal(dockTransform({left:500,top:400,width:200,height:60},{left:84,top:20,width:100,height:24}),
    'translate(-416px, -380px) scale(0.5, 0.4)')
  assert.equal(dockTransform({left:0,top:0,width:0,height:100},{left:0,top:0,width:44,height:44}),null)
})
test('intro remains short and uses real header anchors',()=>{
  const duration=INTRO_TIMING.pause+INTRO_TIMING.play+INTRO_TIMING.loading+INTRO_TIMING.letter+9*INTRO_TIMING.stagger+INTRO_TIMING.hold+INTRO_TIMING.dock
  assert.ok(duration<3000)
  const header=readFileSync('site/src/components/layout/Header.tsx','utf8')
  assert.match(header,/data-brand-logo/)
  assert.match(header,/data-brand-word/)
  const intro=readFileSync('site/src/hooks/use-intro-animation.ts','utf8')
  assert.match(intro,/prefers-reduced-motion/)
  assert.match(intro,/getBoundingClientRect/)
})
