import { mkdirSync, copyFileSync } from 'node:fs'
import { resolve } from 'node:path'
mkdirSync(resolve('dist/data'), { recursive: true })
for (const name of ['catalog.json', 'playable.json']) {
  copyFileSync(resolve('site/data', name), resolve('dist/data', name))
}
