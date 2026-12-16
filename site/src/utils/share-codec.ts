import type { SharedList } from '../types/shared-list.ts'

export const SHARE_PREFIX = 'v1_'
export const MAX_SHARE_IDS = 5000
export const MAX_SHARE_TOKEN = 16000
const MAX_DECODE_BYTES = 512 * 1024
const MAX_ID_LENGTH = 160
export const MAX_SHARE_NAME = 60

export function normalizeShareName(value: string) {
  return value.normalize('NFC').replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g,' ')
    .trim().replace(/\s+/g,' ')
}
function validate(value: unknown): SharedList {
  if (!Array.isArray(value) || value.length !== 2 || typeof value[0] !== 'string' || !Array.isArray(value[1]))
    throw new Error('Formato de lista inválido.')
  const name = normalizeShareName(value[0])
  if (!name || name.length > MAX_SHARE_NAME) throw new Error('Informe um nome de até 60 caracteres.')
  if (!value[1].length || value[1].length > MAX_SHARE_IDS) throw new Error('Quantidade de filmes inválida.')
  const ids: string[] = []
  for (const id of value[1]) {
    if (typeof id !== 'string' || !id || id.length > MAX_ID_LENGTH || /[\u0000-\u001f\u007f]/.test(id))
      throw new Error('Identificador de filme inválido.')
    ids.push(id)
  }
  return { name, ids: [...new Set(ids)] }
}
function toBase64Url(bytes: Uint8Array) {
  let binary = ''
  for (let offset = 0; offset < bytes.length; offset += 8192)
    binary += String.fromCharCode(...bytes.subarray(offset,offset+8192))
  return btoa(binary).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')
}
function fromBase64Url(token: string) {
  if (!/^[A-Za-z0-9_-]+$/.test(token) || token.length % 4 === 1)
    throw new Error('Link de lista inválido.')
  const base64 = token.replace(/-/g,'+').replace(/_/g,'/').padEnd(Math.ceil(token.length/4)*4,'=')
  return Uint8Array.from(atob(base64),character => character.charCodeAt(0))
}
async function readBounded(stream: ReadableStream<Uint8Array>, maxBytes: number) {
  const reader = stream.getReader()
  const chunks: Uint8Array[] = []
  let length = 0
  try {
    while (true) {
      const {done,value} = await reader.read()
      if (done) break
      length += value.byteLength
      if (length > maxBytes) {
        await reader.cancel()
        throw new Error('A lista excede o tamanho permitido.')
      }
      chunks.push(value)
    }
  } finally { reader.releaseLock() }
  const result = new Uint8Array(length)
  let offset = 0
  for (const chunk of chunks) { result.set(chunk,offset); offset += chunk.byteLength }
  return result
}

export async function encodeSharedList(name: string, ids: Iterable<string>) {
  const data = validate([name,[...new Set(ids)]])
  const bytes = new TextEncoder().encode(JSON.stringify([data.name,data.ids]))
  if (bytes.byteLength > MAX_DECODE_BYTES) throw new Error('A lista excede o tamanho permitido.')
  if (typeof CompressionStream === 'undefined') throw new Error('Atualize seu navegador para compartilhar listas.')
  // Standard Deflate (zlib) is supported on more browsers than deflate-raw.
  const stream = new Blob([bytes]).stream().pipeThrough(new CompressionStream('deflate'))
  const compressed = await readBounded(stream,MAX_SHARE_TOKEN)
  const token = SHARE_PREFIX + toBase64Url(compressed)
  if (token.length > MAX_SHARE_TOKEN) throw new Error('A lista é grande demais para compartilhar em um único link.')
  return token
}
export async function decodeSharedList(token: string): Promise<SharedList> {
  if (!token.startsWith(SHARE_PREFIX) || token.length > MAX_SHARE_TOKEN)
    throw new Error('Link de lista inválido ou versão não suportada.')
  if (typeof DecompressionStream === 'undefined') throw new Error('Atualize seu navegador para abrir listas compartilhadas.')
  const bytes = fromBase64Url(token.slice(SHARE_PREFIX.length))
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'))
  const decoded = await readBounded(stream,MAX_DECODE_BYTES)
  return validate(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(decoded)))
}
