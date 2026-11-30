<script setup lang="ts">
import { preserveRareGlyphs } from '../hanScript'
// 乾隆大藏经阅读页：/乾隆大藏经/read?t=部号&p=分册
// 正文从 /canon/qianlong/<部号>/<分册>.json 读取（由 scripts/qianlong_build.py 自动生成）。
// 一部经太长时分成几册（如《大般若经》每十卷一册），只载入当前这一册，手机上也不卡。
// 正文是简体；读者切到繁体时，载入后再整体转成繁体，和网站其他页面一致。
// 每次显示完成后发出 dt-reader 事件，让“划线收藏”知道当前是哪部经、哪一册。
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { withBase } from 'vitepress'
import { T, watchScript, isTrad } from '../saved'
import GaijiText from './GaijiText.vue'

const props = withDefaults(defineProps<{ collection?: string }>(), { collection: 'qianlong' })
const isJiaxing = props.collection === 'jiaxing'
const NAME = isJiaxing ? '嘉兴大藏经' : '乾隆大藏经'
const routeName = isJiaxing ? '嘉兴藏' : NAME
let toSimple = (s: string) => s
const sourceCode = ref('')
const sourceTitle = ref('')
const sourceNote = ref('')
const managed = computed(() => isJiaxing || !!sourceCode.value)
const display = (s: string) => managed.value && !isTrad.value ? toSimple(s || '') : s
const displayName = () => managed.value ? (isJiaxing ? T(NAME, '嘉興大藏經') : T(NAME, '乾隆大藏經')) : NAME
const sourceLabel = computed(() => {
  const c = sourceCode.value[0]
  return c === 'L' ? T('乾隆藏', '乾隆藏') : c === 'T' ? T('大正藏', '大正藏') : c === 'X' ? T('卍续藏', '卍續藏') : c === 'P' ? T('永乐北藏', '永樂北藏') : c === 'J' ? T('嘉兴藏', '嘉興藏') : c === 'B' ? T('大藏经补编', '大藏經補編') : ''
})
const sectionPath = (sec: string) => isJiaxing ? (sec === '正藏' ? '正藏' : '续藏') : sec
const dataPath = `/canon/${props.collection}`
const source = ref('')
const header = ref('')

interface Entry { t: string; no: number; title: string; juan: string; by: string; sec: string; parts: string[]; toc?: number }
type Block = [string, string]
const entry = ref<Entry | null>(null)
const blocks = ref<Block[]>([])
const part = ref(1)
const error = ref('')
const loading = ref(true)
const root = ref<HTMLElement | null>(null)

let catalogP: Promise<Entry[]> | null = null
const catalog = () => (catalogP ||= (async () => {
  const raw: Entry[] = await fetch(withBase(`${dataPath}/catalog.json`)).then(r => { if (!r.ok) throw Error("catalog"); return r.json() })
  if (!Array.isArray(raw)) throw Error("catalog")
  if (isJiaxing) return raw
  const extra: Entry[] = await fetch(withBase(`${dataPath}/supplement.json`)).then(r => { if (r.status === 404) return []; if (!r.ok) throw Error("supplement"); return r.json() })
  if (!Array.isArray(extra)) throw Error("supplement")
  return [...raw.map(e => e.t === '1490' && e.title === '妙法莲华经文句' ? { ...e, no: 1491 } : e), ...extra]
})().catch(err => { catalogP = null; throw err }))
const total = computed(() => entry.value?.parts.length || 0)

// 卷目：整部经的每一卷，点了就到那一卷（多册的经读 toc.json，单册的就从本册正文里取）
type TocItem = [number, number, string, string]   // [第几册, 第几块, 卷名, 品名]
const toc = ref<TocItem[]>([])
const tocOpen = ref(false)
const tocItems = computed<TocItem[]>(() => toc.value.length
  ? toc.value
  : blocks.value.map((b, i) => [part.value, i, b[1], blocks.value[i + 1]?.[0] === 'h' ? blocks.value[i + 1][1] : ''] as TocItem).filter((x) => blocks.value[x[1]][0] === 'j'))
const juanShort = (s: string) => {
  const m = s.match(/卷(第*[一二三四五六七八九十百千零〇]+(之?[上中下])?|[上中下])/)
  return m ? m[0].replace(/第+/, '第') : s
}
let tocFor = ''
async function loadToc(e: Entry) {
  if (tocFor === e.t) return
  tocFor = e.t
  toc.value = []
  if (!e.toc) return
  try {
    const r = await fetch(withBase(`${dataPath}/${encodeURIComponent(e.t)}/toc.json`))
    if (!r.ok) throw Error("toc")
    const data = await r.json()
    if (!Array.isArray(data)) throw Error("toc")
    if (tocFor === e.t) toc.value = data
  } catch { if (tocFor === e.t) tocFor = '' }
}

function readQuery() {
  const q = new URLSearchParams(location.search)
  return { t: q.get('t') || '', p: Math.max(1, parseInt(q.get('p') || '1', 10) || 1) }
}

/* ---------- 简繁 ---------- */
let s2t: ((s: string) => string) | null = null
async function toTradIfNeeded() {
  if (document.documentElement.getAttribute('data-script') !== 'traditional' || !root.value) return
  if (!s2t) {
    const OpenCC: any = await import('opencc-js')
    s2t = preserveRareGlyphs(OpenCC.Converter({ from: 'cn', to: 'tw' }))
  }
  const walker = document.createTreeWalker(root.value, NodeFilter.SHOW_TEXT)
  let n: Node | null
  while ((n = walker.nextNode())) {
    const t = n as Text
    if (t.data.trim()) t.data = s2t!(t.data)
  }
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
    if (!e) throw new Error('nf')
    p = Math.min(p, e.parts.length)
    const r = await fetch(withBase(`${dataPath}/${encodeURIComponent(t)}/${p}.json`))
    if (!r.ok) throw new Error('nf')
    const d = await r.json()
    sourceCode.value = d.sourceCode || ''
    sourceTitle.value = d.sourceTitle || ''
    sourceNote.value = d.sourceNote || ''
    if (managed.value) {
      const OpenCC = await import('opencc-js')
      toSimple = preserveRareGlyphs(OpenCC.Converter({ from: 'tw', to: 'cn' }))
    }
    entry.value = e
    loadToc(e)
    part.value = p
    blocks.value = d.blocks
    source.value = d.source || ''
    header.value = d.header || ''
    if (push) history.pushState(null, '', `${location.pathname}?t=${encodeURIComponent(t)}&p=${p}`)
    document.title = `${display(e.title)} · ${displayName()}`
    await nextTick()
    if (!managed.value) await toTradIfNeeded()
    window.dispatchEvent(new CustomEvent('dt-reader', {
      detail: {
        path: decodeURIComponent(location.pathname).replace(/\.html$/, '') + `?t=${t}&p=${p}`,
        title: display(e.title) + (e.parts.length > 1 ? `（${e.parts[p - 1]}）` : ''),
        cat: NAME,
        src: ''
      }
    }))
  } catch {
    error.value = T('找不到这一部经，请从目录重新进入', '找不到這一部經，請從目錄重新進入')
  } finally {
    loading.value = false
  }
}

function go(p: number) {
  if (!entry.value || p < 1 || p > total.value || p === part.value) return
  load(true, entry.value.t, p).then(() => window.scrollTo({ top: 0 }))
}
function scrollToBlock(i: number, smooth = true) {
  const el = document.getElementById(`ql-${i}`)
  if (el) window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 80, behavior: smooth ? 'smooth' : 'auto' })
}
async function jump(p: number, i: number) {
  tocOpen.value = false
  if (!entry.value) return
  if (p !== part.value) {
    await load(true, entry.value.t, p)
    await nextTick()
    scrollToBlock(i, false)
  } else scrollToBlock(i)
}
const readerPath = computed(() => entry.value && typeof location !== 'undefined'
  ? decodeURIComponent(location.pathname).replace(/\.html$/, '') + `?t=${entry.value.t}&p=${part.value}` : '')
const onPop = () => load(false)

onMounted(() => { watchScript(); load(false); window.addEventListener('popstate', onPop) })
onBeforeUnmount(() => window.removeEventListener('popstate', onPop))
</script>

<template>
  <div ref="root" class="dt-reader dt-ql-reader" :data-script-managed="managed ? '' : null">
    <p class="dt-crumb">
      <a :href="withBase(`/${routeName}/`)">{{ displayName() }}</a>
      <template v-if="entry">
        <span> › </span>
        <a :href="withBase(`/${routeName}/${sectionPath(entry.sec)}`)">{{ display(entry.sec) }}</a>
      </template>
    </p>

    <p v-if="error" class="dt-reader-err">{{ error }} <button class="dt-tool" type="button" @click="load(false)">{{ T('重试', '重試') }}</button></p>

    <template v-else-if="entry">
      <h1 class="dt-ql-title">{{ display(entry.title) }}</h1>
      <div class="dt-reader-meta dt-ql-meta-line">
        <span>{{ props.collection === 'jiaxing' ? entry.t : `第${entry.no}部` }}</span>
        <span v-if="entry.juan">{{ display(entry.juan) }}</span>
        <span v-if="entry.by">{{ display(entry.by) }}</span>
      </div>
      <div v-if="total > 1" class="dt-reader-meta dt-ql-pickrow">
        <span class="dt-reader-pick">
          {{ T('分册', '分冊') }}
          <select :value="part" @change="go(+($event.target as HTMLSelectElement).value)">
            <option v-for="(pt, i) in entry.parts" :key="i" :value="i + 1">{{ i + 1 }}（{{ display(pt) }}）</option>
          </select>
          {{ T('共', '共') }} {{ total }} {{ T('册', '冊') }}
        </span>
      </div>
      <div v-if="tocItems.length > 1" class="dt-ql-toc">
        <button class="dt-tool dt-ql-tocbtn" type="button" :aria-expanded="tocOpen" @click="tocOpen = !tocOpen">
          {{ T('卷目', '卷目') }}（{{ tocItems.length }} {{ T('卷', '卷') }}）{{ tocOpen ? '▴' : '▾' }}
        </button>
        <ol v-if="tocOpen" class="dt-ql-toclist">
          <li v-for="(x, k) in tocItems" :key="k" :class="{ here: x[0] === part }">
            <a href="javascript:void 0" @click.prevent="jump(x[0], x[1])">
              <span class="dt-ql-tocj">{{ display(juanShort(x[2])) }}</span><span v-if="x[3]" class="dt-ql-tocp">{{ display(x[3]) }}</span>
            </a>
          </li>
        </ol>
      </div>

      <details :key="entry.t + '-' + part" class="dt-ql-source">
        <summary>{{ T('文献来源', '文獻來源') }}<span v-if="sourceCode" class="dt-ql-source-code"> · {{ sourceCode }}</span></summary>
        <div class="dt-ql-source-content">
          <p v-if="sourceCode">{{ 'CBETA ' + sourceLabel + ' ' + sourceCode }}<template v-if="sourceTitle && display(sourceTitle) !== display(entry.title)"> · {{ display(sourceTitle) }}</template></p>
          <p v-else>{{ isJiaxing ? T('CBETA 嘉兴大藏经（新文丰版）', 'CBETA 嘉興大藏經（新文豐版）') : T('乾隆大藏经文字本', '乾隆大藏經文字本') }}</p>
          <p v-if="sourceNote" class="dt-ql-source-note">{{ display(sourceNote) }}</p>
          <p v-if="source" class="dt-ql-source-links"><a :href="source">{{ T('原始 XML', '原始 XML') }}</a><a href="https://cbeta.org/copyright">{{ T('授权说明', '授權說明') }}</a></p>
          <details v-if="header" class="dt-ql-source-details"><summary>{{ T('原始文献标头', '原始文獻標頭') }}</summary><pre translate="no">{{ header }}</pre></details>
        </div>
      </details>
      <div class="dt-ql-body" :class="{ dim: loading }"
        :data-reader-path="readerPath"
        :data-reader-title="display(entry.title) + (entry.parts.length > 1 ? `（${entry.parts[part - 1]}）` : '')"
        :data-reader-cat="NAME">
        <template v-for="(b, i) in blocks" :key="part + '-' + i">
          <h2 v-if="b[0] === 'j'" :id="`ql-${i}`" class="dt-ql-juan"><GaijiText :text="display(b[1])" /></h2>
          <h3 v-else-if="b[0] === 'h'" class="dt-ql-h"><GaijiText :text="display(b[1])" /></h3>
          <p v-else-if="b[0] === 'b'" class="dt-ql-by"><GaijiText :text="display(b[1])" /></p>
          <p v-else-if="b[0] === 'v'" class="dt-ql-v"><GaijiText :text="display(b[1])" /></p>
          <p v-else-if="b[0] === 'e' || b[0] === 'n'" class="dt-ql-end"><GaijiText :text="display(b[1])" /></p>
          <p v-else-if="b[0] === 'k'" class="dt-ql-k"><GaijiText :text="display(b[1])" /></p>
          <p v-else class="dt-ql-p"><GaijiText :text="display(b[1])" /></p>
        </template>
      </div>

      <nav v-if="total > 1" class="dt-reader-nav">
        <button class="dt-tool" type="button" :disabled="part <= 1" @click="go(part - 1)">‹ {{ T('上一册', '上一冊') }}</button>
        <span>{{ part }} / {{ total }}</span>
        <button class="dt-tool" type="button" :disabled="part >= total" @click="go(part + 1)">{{ T('下一册', '下一冊') }} ›</button>
      </nav>
    </template>

    <p v-else class="dt-reader-wait">{{ T('载入中……', '載入中……') }}</p>
  </div>
</template>
