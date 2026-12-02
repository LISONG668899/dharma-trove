// ============================================================
// 阅读页篇名（2026-12-03）：从各藏文文集首页（docs/<文集>/index.md）的篇目里，
// 取出每一篇的起始位置（pg=扫描页号 或 rec=TEI 记录号）、藏文篇名与中文篇名，
// 写成 docs/public/canon-toc/<文集代号>.json。阅读页（CanonReader）据此在每篇开头
// 显示藏汉篇名，并在标题下显示当前所读篇名。构建前自动运行，不必手动维护。
// ============================================================
import { readFileSync, readdirSync, existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const docs = 'docs'
const out = join(docs, 'public', 'canon-toc')
mkdirSync(out, { recursive: true })
const unesc = (s) => s.replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").trim()

let total = 0
for (const dir of readdirSync(docs)) {
  const read = join(docs, dir, 'read.md'), index = join(docs, dir, 'index.md')
  if (!existsSync(read) || !existsSync(index)) continue
  const coll = (readFileSync(read, 'utf8').match(/<CanonReader\s+coll="([\w-]+)"/) || [])[1]
  if (!coll) continue
  const md = readFileSync(index, 'utf8')
  const toc = {}
  // 一篇一条目的文集（珍宝教授藏、钦哲全集等）：链接只有 t=（或 p=），整条目就是这一篇，篇名记在 $titles
  const li = /<li[^>]*>.*?<a href="[^"]*?read\?t=([\w-]+)(?:&amp;(pg|rec|p)=([\w-]+))?">(.*?)<\/a><\/li>/g
  for (const m of md.matchAll(li)) {
    const [, t, kind, key, inner] = m
    const bo = unesc((inner.match(/<span class="dt-bo"[^>]*>(.*?)<\/span>/) || [])[1] || '')
    const zh = unesc((inner.match(/<span class="zh">(.*?)<\/span>/) || [])[1] || '')
    if (!bo || !zh) continue
    if (kind === 'pg' || kind === 'rec') (toc[t] ||= []).push([kind === 'pg' ? Number(key) : key, bo, zh])
    else (toc.$titles ||= {})[t] = [bo, zh]
  }
  const n = Object.entries(toc).reduce((a, [k, v]) => a + (k === '$titles' ? Object.keys(v).length : v.length), 0)
  if (!n) continue
  writeFileSync(join(out, `${coll}.json`), JSON.stringify(toc))
  total += n
  console.log(`阅读页篇名：${dir}（${coll}）${n} 篇`)
}
console.log(`阅读页篇名共 ${total} 篇，已写入 ${out}`)
