<script setup lang="ts">
// 藏文原典阅读页：/甘珠尔/read?t=经号&p=分段
// 正文从 /canon/<kangyur|tengyur>/<经号>/<分段>.json 读取（由 scripts/canon_build.py 自动生成），
// 每一面（如“ཀ 1b”）排成一段，段首小字标出函与叶码。
// 切换分段不重新载入整页；每次显示完成后发出 dt-reader 事件，
// 让“划线收藏 / 机器翻译”知道当前是哪部经、哪一段。
import { computed, onBeforeUnmount, onMounted, ref, nextTick } from 'vue'
import { withBase } from 'vitepress'

const NAME = {
  kangyur: { zh: '甘珠尔', bo: 'བཀའ་འགྱུར།', volume: false },
  tengyur: { zh: '丹珠尔', bo: 'བསྟན་འགྱུར།', volume: false },
  taranatha: { zh: '多罗那他全集', bo: 'ཇོ་ནང་རྗེ་བཙུན་ཏཱ་ར་ནཱ་ཐའི་གསུང་འབུམ།', volume: true },
  longchenpa: { zh: '龙钦巴大师全集', bo: 'ཀློང་ཆེན་གསུང་འབུམ།', volume: true },
  'sheja-dzod': { zh: '所知藏', bo: 'ཤེས་བྱ་ཀུན་ཁྱབ་མཛོད།', volume: true },
  'kagyu-ngag-dzod': { zh: '噶举密咒藏', bo: 'བཀའ་བརྒྱུད་སྔགས་མཛོད།', volume: true },
  'rinchen-terdzod': { zh: '大宝伏藏', bo: 'རིན་ཆེན་གཏེར་མཛོད་ཆེན་མོ།', volume: true },
  'dam-ngag-dzod': { zh: '珍宝教授藏', bo: 'གདམས་ངག་མཛོད།', volume: true },
  'jigme-lingpa': { zh: '晋美林巴全集', bo: 'འཇིགས་མེད་གླིང་པའི་གསུང་འབུམ།', volume: true },
  'gyachen-kadzod': { zh: '广大教言藏', bo: 'རྒྱ་ཆེན་བཀའ་མཛོད།', volume: true },
  'tsele-natsok': { zh: '策勒那措让卓全集', bo: 'རྩེ་ལེ་སྣ་ཚོགས་རང་གྲོལ་གྱི་གསུང་འབུམ།', volume: true },
  'khenpo-ngakchung': { zh: '堪布阿琼全集', bo: 'མཁན་པོ་ངག་དབང་དཔལ་བཟང་གི་གསུང་འབུམ།', volume: true },
  'penor-second': { zh: '第二世贝诺法王全集', bo: 'ཐུབ་བསྟན་ཆོས་ཀྱི་གླང་པོའི་གསུང་འབུམ།', volume: true },
  'karmapa-third': { zh: '第三世噶玛巴全集', bo: 'ཀརྨ་པ་རང་བྱུང་རྡོ་རྗེའི་གསུང་འབུམ།', volume: true },
  'khyentse-wangpo': { zh: '蒋扬钦哲旺波全集', bo: 'འཇམ་དབྱངས་མཁྱེན་བརྩེའི་དབང་པོའི་བཀའ་འབུམ།', volume: true },
  'mipham': { zh: '麦彭仁波切全集', bo: 'མི་ཕམ་རིན་པོ་ཆེའི་གསུང་འབུམ།', volume: true },
}
const props = defineProps<{ coll: keyof typeof NAME }>()
const name = computed(() => NAME[props.coll])

interface Entry { t: string; toh: string; title: string; sec: string; parts: [string, string][]; edition?: string; zh?: string; bo?: string }
const entry = ref<Entry | null>(null)
const paras = ref<[string, string][]>([])
const part = ref(1)
const error = ref('')
const loading = ref(true)

let catalogP: Promise<Entry[]> | null = null
const catalog = () => (catalogP ||= fetch(withBase(`/canon/${props.coll}/catalog.json`)).then(async r => {
  if (!r.ok) throw new Error(`catalog HTTP ${r.status}`)
  const data = await r.json()
  if (!Array.isArray(data)) throw new Error('Invalid catalog')
  return data as Entry[]
}).catch(err => { catalogP = null; throw err }))

// 各篇藏汉篇名（scripts/reader_toc.mjs 由文集首页篇目生成）：{ 卷号: [[页号或记录号, 藏文, 中文], ...] }
type TocMark = [number | string, string, string]
let tocP: Promise<Record<string, any>> | null = null
const tocData = () => (tocP ||= fetch(withBase(`/canon-toc/${props.coll}.json`))
  .then(r => r.ok ? r.json() : {}).catch(() => ({})))
/** 本段各篇开头所在的段落序号 → 篇名 */
const heads = ref<Record<number, [string, string][]>>({})
/** 本段第一段所在的那一篇（本段从某篇中间开始时显示） */
const carry = ref<[string, string] | null>(null)
const DIGIT = '༠༡༢༣༤༥༦༧༨༩'
const volNo = (title: string) => {
  const m = title.match(/པོད་([༠-༩]+)/)
  return m ? Number([...m[1]].map(c => DIGIT.indexOf(c)).join('')) : 0
}
/** 一篇一条目的文集：本条目的中文篇名 */
const workZh = ref('')
const zhTitle = computed(() => {
  const e = entry.value
  if (!e) return ''
  if (e.zh) return e.zh
  if (workZh.value) return workZh.value
  const n = name.value.volume ? volNo(e.title) : 0
  return n ? `${name.value.zh} · 第 ${n} 卷` : ''
})
async function placeHeads(e: Entry, p: number) {
  const data = await tocData()
  workZh.value = data.$titles?.[e.t]?.[1] || ''
  const marks: TocMark[] = Array.isArray(data[e.t]) ? data[e.t] : []
  const h: Record<number, [string, string][]> = {}
  let before: TocMark | null = null
  const first = paras.value[0]?.[0] || ''
  for (const m of marks) {
    const [key, bo, zh] = m
    const byPage = typeof key === 'number'
    const inPart = byPage ? partOfPage(e, key) === p : partOfRec(e, key) === p
    const idx = inPart ? paras.value.findIndex(([l]) => byPage ? labelPage(l) >= key : labelRec(l) >= key) : -1
    if (idx >= 0) (h[idx] ||= []).push([bo, zh])
    const pre = byPage ? key <= labelPage(first) : key <= labelRec(first)
    if (pre && !(idx === 0)) before = m
  }
  heads.value = h
  carry.value = !h[0] && before ? [before[1], before[2]] : null
}

const secSlug = (s: string) => s.replace(/[།༎\s]/g, '')
const total = computed(() => entry.value?.parts.length || 0)

// The complete original reference stays in the dataset and DOM for citation.
// Only the visual label is shortened; TEI record/page numbers restart per record.
function displayRef(label: string) {
  if (!name.value.volume) return label
  const tei = label.match(/\bUT[\w-]+-(\d+)\s*·\s*([^·]+)$/)
  if (tei) {
    const record = Number(tei[1])
    const page = tei[2].trim()
    return entry.value?.t.startsWith('UT') && /-\d{3}-\d{4}$/.test(entry.value.t)
      ? page : `${record}·${page}`
  }
  const page = label.match(/(?:^|\s)(\d+[ab]?)$/)
  return page ? page[1] : label
}

const readerMeta = computed(() => entry.value ? {
  path: typeof location === 'undefined' ? '' : decodeURIComponent(location.pathname).replace(/\.html$/, '') + `?t=${entry.value.t}&p=${part.value}`,
  title: entry.value.title + (entry.value.parts.length > 1 ? `（${part.value}/${entry.value.parts.length}）` : ''),
  cat: name.value.zh,
  src: `/canon/${props.coll}/${entry.value.t}/${part.value}.json`
} : null)

function readQuery() {
  const q = new URLSearchParams(location.search)
  // pg=页号：从文集首页的篇目跳进来，打开该页所在的分段并滚到那一页
  const pg = parseInt(q.get('pg') || '', 10)
  // rec=记录号：TEI 文集（如龙钦巴大师全集）一篇一条记录，页码各篇重起，按记录号跳
  const rec = q.get('rec') || ''
  return { t: q.get('t') || '', p: Math.max(1, parseInt(q.get('p') || '1', 10) || 1), pg: pg > 0 ? pg : 0, rec: /^[\w-]+$/.test(rec) ? rec : '', hasP: q.has('p') }
}
/** 段首标签形如“པོད་༡། UT1KG4884-001-0003 · 5”，取记录号 */
const labelRec = (label: string) => (label.match(/\b(UT[\w]+-\d+-\d+)\b/) || [])[1] || ''
function partOfRec(e: Entry, rec: string) {
  let found = 1
  e.parts.forEach((pt, i) => { const r = labelRec(pt[1]); if (r && r <= rec) found = i + 1 })
  return found
}
function scrollToRec(rec: string) {
  const body = document.querySelector('.dt-reader-body')
  if (!body) return
  const el = [...body.querySelectorAll<HTMLElement>('p[data-f]')].find(x => labelRec(x.dataset.f || '') >= rec)
  if (!el) return
  window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 90) })
  el.classList.add('dt-target')
  setTimeout(() => el.classList.remove('dt-target'), 2600)
}
/** 段首标签形如“པོད་༥། 113”，取末尾的页号 */
const labelPage = (label: string) => parseInt((label.match(/(\d+)\s*$/) || [])[1] || '', 10) || 0
function partOfPage(e: Entry, pg: number) {
  let found = 1
  e.parts.forEach((pt, i) => { const n = labelPage(pt[1]); if (n && n <= pg) found = i + 1 })
  return found
}
function scrollToPage(pg: number) {
  const body = document.querySelector('.dt-reader-body')
  if (!body) return
  const el = [...body.querySelectorAll<HTMLElement>('p[data-f]')].find(x => labelPage(x.dataset.f || '') >= pg)
  if (!el) return
  window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 90) })
  el.classList.add('dt-target')
  setTimeout(() => el.classList.remove('dt-target'), 2600)
}

async function load(push = false, t?: string, p?: number) {
  const q = readQuery()
  t = t ?? q.t
  p = p ?? q.p
  loading.value = true
  error.value = ''
  try {
    const cat = await catalog()
    const e = cat.find((x) => x.t === t)
    if (!e) throw new Error('entry-not-found')
    const jump = !push && q.pg && q.t === t ? q.pg : 0
    if (jump && !q.hasP) p = partOfPage(e, jump)
    const jumpRec = !push && q.rec && q.t === t ? q.rec : ''
    if (jumpRec && !q.hasP) p = partOfRec(e, jumpRec)
    p = Math.min(p, e.parts.length)
    const r = await fetch(withBase(`/canon/${props.coll}/${encodeURIComponent(t)}/${p}.json`))
    if (!r.ok) throw new Error(`body HTTP ${r.status}`)
    const d = await r.json()
    entry.value = e
    part.value = p
    // Keep paired shad together in the older canon datasets as well.
    // Only whitespace changes in the display; source verification ignores it.
    paras.value = (d.paras as [string, string][]).map(([label, text]): [string, string] => [
      label, text.replace(/([།༎༏༐༑༔])\s+(?=[།༎༏༐༑༔])/g, '$1\u00a0')
    ])
    const url = `${location.pathname}?t=${encodeURIComponent(t)}&p=${p}`
    if (push) history.pushState(null, '', url)   // 翻到别的分段时不再带搜索词
    heads.value = {}
    carry.value = null
    placeHeads(e, p).catch(() => {})
    document.title = `${e.title} · ${name.value.zh}`
    await nextTick()
    setTimeout(markQuery, 60)
    if (jump) setTimeout(() => scrollToPage(jump), 80)
    if (jumpRec) setTimeout(() => scrollToRec(jumpRec), 80)
    window.dispatchEvent(new CustomEvent('dt-reader', {
      detail: readerMeta.value
    }))
  } catch (err) {
    error.value = err instanceof Error && err.message === 'entry-not-found'
      ? '找不到这一部经论，请从目录重新进入'
      : '正文暂时无法加载，请重试'
  } finally {
    loading.value = false
  }
}

/** 从搜索结果进来（地址带 &q=…）：把查询的字在正文里标出来，并滚到第一处 */
/** 段落正文：转义后把 \ue001…\ue002（小字注释，如 PKTC 录入本的 yig chung）排成小号字 */
const esc = (t: string) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
function bodyHtml(t: string) {
  if (t.indexOf('\ue001') < 0) return esc(t)
  return esc(t).replace(/\ue001/g, '<span class="dt-yc">').replace(/\ue002/g, '</span>')
}
function markQuery() {
  const H = (window as any).Highlight, reg = (CSS as any).highlights
  const q = new URLSearchParams(location.search).get('q') || ''
  if (reg) reg.delete('dt-find')
  if (!q) return
  const body = document.querySelector('.dt-reader-body')
  if (!body) return
  const ranges: Range[] = []
  for (const p of body.querySelectorAll('p')) {
    // 一段可能含小字注释（多个文字节点）：把全段文字连起来找，再映射回各节点
    const map: [Text, number][] = []
    let flat = ''
    const walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT)
    for (let n = walker.nextNode() as Text | null; n; n = walker.nextNode() as Text | null) {
      for (let i = 0; i < n.data.length; i++) if (!/\s/.test(n.data[i])) { flat += n.data[i]; map.push([n, i]) }
    }
    let at = flat.indexOf(q)
    while (at >= 0) {
      const r = document.createRange()
      const a = map[at], b = map[at + q.length - 1]
      r.setStart(a[0], a[1]); r.setEnd(b[0], b[1] + 1)
      ranges.push(r)
      at = flat.indexOf(q, at + q.length)
    }
  }
  if (H && reg && ranges.length) reg.set('dt-find', new H(...ranges))
  if (ranges.length) {
    const el = ranges[0].startContainer.parentElement
    const top = ranges[0].getBoundingClientRect().top + window.scrollY - window.innerHeight / 3
    window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' })
    void el
  }
}

function go(p: number) {
  if (!entry.value || p < 1 || p > total.value || p === part.value) return
  load(true, entry.value.t, p).then(() => window.scrollTo({ top: 0 }))
}
const onPop = () => load(false)

onMounted(() => { load(false); window.addEventListener('popstate', onPop) })
onBeforeUnmount(() => window.removeEventListener('popstate', onPop))
</script>

<template>
  <!-- translate="no"：告诉浏览器和谷歌翻译这里的藏文不必翻译，少弹出谷歌翻译按钮 -->
  <div class="dt-reader notranslate" translate="no">
    <p class="dt-crumb">
      <a :href="withBase(`/${name.zh}/`)">{{ name.zh }}</a>
      <template v-if="entry && !name.volume">
        <span> › </span>
        <a :href="withBase(`/${name.zh}/${secSlug(entry.sec)}`)" class="dt-bo">{{ entry.sec }}</a>
      </template>
    </p>

    <p v-if="error" class="dt-reader-err">{{ error }} <button class="dt-tool" type="button" @click="load(false)">重试</button></p>

    <template v-else-if="entry">
      <h1 class="dt-reader-title dt-bo">{{ entry.bo || entry.title }}</h1>
      <p v-if="zhTitle" class="dt-reader-zh">{{ zhTitle }}</p>
      <div class="dt-reader-meta">
        <span v-if="entry.edition">{{ entry.edition }}</span>
        <span v-if="entry.toh">Toh {{ entry.toh }}</span>
        <span v-if="total > 1" class="dt-reader-pick">
          <span>第</span>
          <select :value="part" aria-label="阅读分段" @change="go(+($event.target as HTMLSelectElement).value)">
            <option v-for="(pt, i) in entry.parts" :key="i" :value="i + 1" :title="pt[1]">{{ i + 1 }}</option>
          </select>
          <span>段 / 共 {{ total }} 段</span>
        </span>
      </div>

      <div class="dt-reader-body" :class="{ dim: loading }" :data-reader-path="readerMeta?.path" :data-reader-title="readerMeta?.title" :data-reader-cat="readerMeta?.cat" :data-reader-src="readerMeta?.src">
        <!-- 函与叶码用 CSS ::before 显示，不进入选中的文字，翻译和收藏只取经文本身 -->
        <!-- 篇名是真正的文字（2026-12-04）：读者可以选中、复制、机器翻译、划线收藏；
             藏文、中文各占一段，选区不会和正文连成一句 -->
        <div v-if="carry" class="dt-art dt-art-carry">
          <p class="dt-art-bo" lang="bo">{{ carry[0] }}</p>
          <p class="dt-art-zh">（接上）{{ carry[1] }}</p>
        </div>
        <template v-for="(pa, i) in paras" :key="part + '-' + i">
          <div v-for="(hd, j) in heads[i] || []" :key="'h' + j" class="dt-art">
            <p class="dt-art-bo" lang="bo">{{ hd[0] }}</p>
            <p class="dt-art-zh">{{ hd[1] }}</p>
          </div>
          <p class="dt-bo-p" lang="bo" :data-f="pa[0]" :data-display-f="displayRef(pa[0])" :title="pa[0]" v-html="bodyHtml(pa[1])"></p>
        </template>
      </div>

      <nav v-if="total > 1" class="dt-reader-nav">
        <button class="dt-tool" type="button" :disabled="part <= 1" @click="go(part - 1)">‹ 上一段</button>
        <span>{{ part }} / {{ total }}</span>
        <button class="dt-tool" type="button" :disabled="part >= total" @click="go(part + 1)">下一段 ›</button>
      </nav>
    </template>

    <p v-else class="dt-reader-wait">载入中……</p>
  </div>
</template>
