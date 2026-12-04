// ============================================================
// 藏文选段机器翻译：POST /api/translate-text   { path, text, lang }
// 读者在《甘珠尔》《丹珠尔》等藏文原典里选中一段藏文，点“机器翻译”，译成简体或繁体白话。
// ------------------------------------------------------------
// 引擎：Dharmamitra / MITRA 佛典翻译引擎（日本东北大学；免费，无需密钥）。
//       浏览器不能直接连它，所以由本站服务器代为请求。
//
// 防滥用：
//   · 只翻译本站页面里真实存在的藏文：服务器按 path 自己取这一页，核对所选文字确在页中，
//     别人无法拿这个接口当免费翻译器。
//   · 每次最多 1500 字符。
//   · 绑定了 KV（变量名 TRANSLATIONS）时，译过的句子存起来，以后任何读者选同一句都直接返回，
//     不再请求，也不会因为读者清除浏览器而丢失。
//
// 礼节：Dharmamitra 是免费公开的服务。正式公开前，请写信到 dharmamitra-project@gmail.com 告知对方。
// ============================================================

import { readCanonAsset } from '../../lib/canon-r2.js'
import { isTibetanCanonAsset, TIBETAN_COLLECTIONS } from '../../lib/tibetan-collections.js'

const MITRA_URL = 'https://dharmamitra.org/api-search/cat-translate/v1/translate'
const MITRA_TIMEOUT_MS = 95000   // 长句可能要 60 秒；对方网关 100 秒截断
const MAX_LEN = 1500

// 目标语言要用接口认得的写法（依 Dharmamitra 官方客户端 dharmamitra-emacs，2026-09）
const TARGET = { zh: 'modern-chinese-simplified', zht: 'modern-chinese-traditional' }
const STYLE = {
  zh: 'balanced. Use established Chinese Buddhist terminology. Output only the translation.',
  zht: 'balanced. Use established Chinese Buddhist terminology. Output only the translation.'
}

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }
  })

const squash = (s) => s.replace(/\s+/g, '')

function decode(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, '')
    .replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"')
    .replace(/&#39;|&#x27;/g, "'").replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/&amp;/g, '&')
}

// ---------- 失败记录 ----------
// 只记：时间、原因、页面、所选藏文的长度和开头几个字、耗时。不记读者 IP、设备等任何个人信息。
// 存在同一个 KV（TRANSLATIONS）里，键以 fail: 开头，90 天后自动删除。查看：/api/translate-log?key=…
async function logFail(env, rec) {
  if (!env.TRANSLATIONS) return
  const at = Date.now()
  const meta = {
    at,
    why: String(rec.why || '').slice(0, 100),
    path: String(rec.path || '').slice(0, 160),
    src: String(rec.src || '').slice(0, 80),
    len: rec.len || 0,
    head: String(rec.head || '').slice(0, 40),
    ms: rec.ms || 0,
    from: rec.from || 'server'
  }
  const key = `fail:${String(9999999999999 - at).padStart(13, '0')}:${Math.random().toString(36).slice(2, 8)}`
  await env.TRANSLATIONS.put(key, '1', { metadata: meta, expirationTtl: 90 * 24 * 3600 }).catch(() => {})
}

async function sha(text) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(buf)].slice(0, 12).map((b) => b.toString(16).padStart(2, '0')).join('')
}

async function viaMitra(text, lang) {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), MITRA_TIMEOUT_MS)
  try {
    const r = await fetch(MITRA_URL, {
      method: 'POST',
      headers: { 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({
        input_tibetan: text,
        target_language: TARGET[lang],
        style_instruction: STYLE[lang],
        focus: 'equal'
      }),
      signal: ctrl.signal
    })
    if (!r.ok) {
      const detail = (await r.text().catch(() => '')).replace(/\s+/g, ' ').slice(0, 60)
      throw new Error('upstream-http-' + r.status + (detail ? ' ' + detail : ''))
    }
    const data = await r.json().catch(() => null)
    if (!data) throw new Error('upstream-bad-json')
    // 官方客户端的清理方式：🔽 是分句符号，换成换行
    const out = typeof data?.translation === 'string'
      ? data.translation.replace(/\r/g, '').replace(/🔽/g, '\n').replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim()
      : ''
    if (!out) throw new Error('upstream-empty')
    return out
  } catch (e) {
    const m = String(e?.message || '')
    if (m.startsWith('upstream-')) throw e
    throw new Error(e?.name === 'AbortError' ? 'upstream-timeout' : 'upstream-network')
  } finally {
    clearTimeout(timer)
  }
}

export async function onRequestPost({ request, env }) {
  let body
  try { body = await request.json() } catch { return json({ ok: false, error: 'bad-request' }, 400) }
  let p = String(body?.path || '')
  const lang = String(body?.lang || '')
  const text = String(body?.text || '').replace(/\s+/g, ' ').trim()
  const started = Date.now()
  const rec = (why) => logFail(env, { why, path: p, src: body?.src, len: text.length, head: text.slice(0, 30), ms: Date.now() - started })
  if (text.length > MAX_LEN) { await rec('too-long'); return json({ ok: false, error: 'too-long' }, 400) }
  if (!STYLE[lang] || !p.startsWith('/') || p.includes('..') || p.length > 600 ||
      text.length < 2 || !/[ༀ-࿿]/.test(text)) {
    return json({ ok: false, error: 'bad-request' }, 400)
  }

  // 核对：所选文字必须出自这一页。
  // 藏文原典的阅读页正文不在网页里，而在 /canon/…/经号/分段.json，这时按 src 核对那个文件。
  const src = String(body?.src || '')
  const useSrc = isTibetanCanonAsset(src)
  if (src && !useSrc) return json({ ok: false, error: 'bad-request' }, 400)
  const sourceURL = new URL(useSrc ? src : p, request.url)
  const pageRes = useSrc
    ? await readCanonAsset(env, sourceURL)
    : await env.ASSETS.fetch(new Request(sourceURL))
  if (!pageRes.ok) { await rec('not-found-' + pageRes.status); return json({ ok: false, error: 'not-found' }, 404) }
  const raw = await pageRes.text()
  let pageText = ''
  if (useSrc) {
    try { pageText = JSON.parse(raw).paras.map((x) => x[1]).join('') } catch { pageText = '' }
  } else {
    pageText = decode(raw)
  }
  // 藏文篇名不在分段文件里，也不在“各卷篇目”等由浏览器现取目录渲染的页面里，
  // 而在 /canon-toc/<文集代号>.json（构建时生成），也一并核对
  if (!squash(pageText).includes(squash(text))) {
    let coll = useSrc ? src.split('/')[2] : ''
    if (!coll) {
      let seg = ''
      try { seg = decodeURIComponent(p.split('/')[1] || '') } catch {}
      coll = Object.keys(TIBETAN_COLLECTIONS).find((k) => TIBETAN_COLLECTIONS[k] === seg) || ''
    }
    if (coll) {
      try {
        const tocRes = await env.ASSETS.fetch(new Request(new URL(`/canon-toc/${coll}.json`, request.url)))
        if (tocRes.ok) {
          const toc = await tocRes.json()
          const titles = []
          for (const [k, v] of Object.entries(toc || {})) {
            if (k === '$titles') { for (const x of Object.values(v || {})) if (Array.isArray(x)) titles.push(String(x[0] || '')) }
            else if (Array.isArray(v)) { for (const m of v) if (Array.isArray(m)) titles.push(String(m[1] || '')) }
          }
          pageText += '\n' + titles.join('\n')
        }
      } catch { /* 篇名表读不到时只按正文核对 */ }
    }
  }
  if (!squash(pageText).includes(squash(text))) { await rec('not-on-page'); return json({ ok: false, error: 'not-on-page' }, 403) }

  // 译过的直接返回
  const key = `sel:${lang}:${await sha(text)}`
  if (env.TRANSLATIONS) {
    const hit = await env.TRANSLATIONS.get(key, 'json').catch(() => null)
    if (hit?.text) return json({ ok: true, text: hit.text, cached: true })
  }

  let out = ''
  let why = ''
  try { out = await viaMitra(text, lang) } catch (e) { why = String(e?.message || 'upstream') }
  if (!out) { await rec(why || 'upstream'); return json({ ok: false, error: 'upstream' }, 502) }

  if (env.TRANSLATIONS) {
    await env.TRANSLATIONS.put(key, JSON.stringify({ text: out, at: Date.now() })).catch(() => {})
  }
  return json({ ok: true, text: out })
}

export async function onRequest() {
  return json({ ok: false, error: 'method-not-allowed' }, 405)
}
