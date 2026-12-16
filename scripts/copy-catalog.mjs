import { mkdirSync, copyFileSync, existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
const root = fileURLToPath(new URL('../', import.meta.url))
if (!existsSync(resolve(root, 'dist/index.html'))) throw new Error('Vite output missing: dist/index.html')
mkdirSync(resolve(root, 'dist/data'), { recursive: true })
for (const name of ['catalog.json', 'playable.json']) {
  copyFileSync(resolve(root, 'site/data', name), resolve(root, 'dist/data', name))
}

console.log('Production output verified:', resolve(root, 'dist'))
