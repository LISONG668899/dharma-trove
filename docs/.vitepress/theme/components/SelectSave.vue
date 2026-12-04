<script setup lang="ts">
// 划线收藏：读者在文章正文里选中一段文字，选区下方出现“划线收藏”按钮；
// 收藏过的段落以后再打开这篇文章，会自动显示金色下划线。
// 选中一段已经划过线的文字，按钮变成“取消划线”。
// 在《甘珠尔》《丹珠尔》等藏文原典里，选中藏文时还会多一个“机器翻译”按钮：
// 选区自动扩到完整的句子（以“།”断句），送到本站服务器 /api/translate-text 翻译，
// 译文可以复制，也可以连同藏文原文一起收藏。
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useData, useRoute, withBase } from 'vitepress'
import { TIBETAN_COLLECTIONS } from '../../../../lib/tibetan-collections.js'
import { expandTibetanRange } from '../selection'
import {
  passages, loadPassages, addPassage, removePassage, passagesOf,
  normPath, squash, isTrad, watchScript, T
} from '../saved'

const route = useRoute()
const { page, frontmatter } = useData()
const CATS = ['唯识', '中观', '华严', '禅宗', '净土', '大手印', '大圆满', '综合', '乾隆大藏经', '嘉兴藏']
const rel = computed(() => page.value.relativePath || '')
const cat = computed(() => rel.value.split('/')[0])
const CANON = Object.values(TIBETAN_COLLECTIONS)
// All Tibetan collections, including subsequently added ones, are selectable.
const isArticle = computed(() => {
  // 藏文文集：阅读页之外，目录页（首页各卷篇目、各部经目）上的藏文篇名也能选中、翻译、收藏
  if (CANON.includes(cat.value)) return true
  if (['乾隆大藏经', '嘉兴藏'].includes(cat.value)) return rel.value.endsWith('/read.md')
  return CATS.includes(cat.value) && !rel.value.endsWith('index.md')
})
// 阅读页（/甘珠尔/read?t=..&p=..）由 CanonReader 告诉我们当前是哪部经、哪一段
const reader = ref<{ path: string; title: string; cat: string; src: string } | null>(null)
const path = computed(() => reader.value?.path || normPath(route.path))
const title = computed(() => reader.value?.title || frontmatter.value.title || page.value.title || '')
function onReader(e: Event) {
  reader.value = (e as CustomEvent).detail
  resetSelection()
  card.value = null
  repaintSoon()
  setTimeout(jumpIfAsked, 150)
}

const btn = ref<{ top: number; left: number; existing: string | null; bo: boolean; mobile: boolean } | null>(null)
const toast = ref('')
let picked = ''
let pickedRange: Range | null = null
let pickedPath = ''
let raf = 0
let hideTimer: ReturnType<typeof setTimeout> | undefined
let touchMode = false

function clearHide() {
  if (hideTimer !== undefined) clearTimeout(hideTimer)
  hideTimer = undefined
}
function resetSelection() {
  clearHide()
  if (raf) cancelAnimationFrame(raf)
  raf = 0
  btn.value = null
  picked = ''
  pickedRange = null
  pickedPath = ''
}
function hideSoon() {
  // Mobile native handles can temporarily collapse the Selection when opening
  // their own toolbar. A new tap, navigation, Escape, or a real selection
  // dismisses/replaces our snapshot, not a transient collapsed event.
  if (btn.value?.mobile) return
  if (hideTimer === undefined) hideTimer = setTimeout(resetSelection, 120)
}
function textOf(range: Range) {
  return range.toString().replace(/\s+/g, ' ').trim()
}
// 划线按钮的位置（2026-12-01 定稿）
// · 手机：手指松开、选区稳定后才出现，固定在屏幕顶部导航栏下方正中。
//   系统的“复制/全选”菜单紧贴选区，谷歌翻译面板在屏幕底部，按钮与两者都不重叠，
//   也离选区两端的拖动柄很远，手指拖动调整范围时碰不到它。
//   选区本身就在屏幕顶部时（系统菜单会落到选区下方），按钮改放到屏幕底部。
// · 电脑：鼠标松开后出现在选区第一行正上方、居中；放不下时放到最后一行下方。
//   谷歌翻译插件的小图标出现在终点下方，不会和它重叠。
const BTN_H = 40
function navBottom() {
  let y = 0
  for (const sel of ['.VPNav', '.VPLocalNav']) {
    const el = document.querySelector<HTMLElement>(sel)
    if (!el) continue
    const r = el.getBoundingClientRect()
    if (r.height && r.bottom > y && r.top < 120 && getComputedStyle(el).display !== 'none') y = r.bottom
  }
  return y
}
function placeButton(range: Range, width: number, mobile: boolean) {
  const rects = [...range.getClientRects()].filter(r => r.width || r.height)
  const box = range.getBoundingClientRect()
  const first = rects[0] || box
  const last = rects[rects.length - 1] || box
  if (mobile) {
    const topDock = navBottom() + 10
    const safeTop = topDock + BTN_H + 70      // 选区上方要留给系统菜单的高度
    const top = first.top < safeTop
      ? window.innerHeight - BTN_H - 18 - (document.querySelector<HTMLElement>('.VPFooter')?.offsetHeight || 0) - (window.visualViewport ? window.innerHeight - window.visualViewport.height : 0)
      : topDock
    return { top: Math.max(8, top), left: window.innerWidth / 2, dock: true }
  }
  const gap = 12
  let top = first.top - gap - BTN_H
  if (top < navBottom() + 6) top = last.bottom + gap + 22   // 下方多让一点，避开翻译插件小图标
  top = Math.max(8, Math.min(top, window.innerHeight - BTN_H - 8))
  const lo = width / 2 + 8, hi = window.innerWidth - width / 2 - 8
  const left = Math.max(lo, Math.min(box.left + box.width / 2, hi))
  return { top, left, dock: false }
}
let pressing = false   // 手指或鼠标还按着时不显示按钮，免得拖选途中误触
function check() {
  raf = 0
  if (!isArticle.value) { resetSelection(); return }
  const sel = window.getSelection()
  const doc = document.querySelector('.vp-doc')
  const readerBody = doc?.querySelector<HTMLElement>('.dt-reader-body, .dt-ql-body')
  if (rel.value.endsWith('read.md')) {
    // The reader's DOM is the fallback if a fast load dispatched the event
    // before the layout listener mounted. Do not act on a loading/old segment.
    if (!readerBody || readerBody.classList.contains('dim')) { resetSelection(); return }
    const data = readerBody.dataset
    if (data.readerPath && data.readerTitle && data.readerCat) {
      if (reader.value?.path !== data.readerPath) reader.value = {
        path: data.readerPath, title: data.readerTitle, cat: data.readerCat, src: data.readerSrc || ''
      }
    }
    if (!reader.value) { resetSelection(); return }
  }
  const root = readerBody || doc
  if (!sel || sel.isCollapsed || !sel.rangeCount || !root) { hideSoon(); return }
  const range = sel.getRangeAt(0)
  if (!root.contains(range.startContainer) || !root.contains(range.endContainer)) { resetSelection(); return }
  const raw = textOf(range)
  const bo = /[\u0F40-\u0FBC]/.test(raw)
  if (!raw || (!bo && squash(raw).length < 2)) { hideSoon(); return }
  clearHide()

  // Snapshot the expanded source once; both Translate and Save use exactly it.
  // Do not move the native selection while the reader is adjusting its handles.
  let expanded = range.cloneRange()
  if (bo) {
    try { expanded = expandTibetanRange(expanded, root) } catch { /* preserve actual selection */ }
  }
  const text = textOf(expanded) || raw
  if (card.value) { resetSelection(); return }
  const mobile = touchMode || window.matchMedia('(pointer: coarse)').matches || window.innerWidth <= 639
  if (pressing) { btn.value = null; return }
  const { top, left, dock } = placeButton(range, bo ? 255 : 132, mobile)
  const matching = passagesOf(path.value).filter(p => squash(p.text) === squash(text))
  const occ = matching.length ? occurrenceOf(text, expanded) : 0
  const existing = matching.find(p => (p.occ || 0) === occ)?.id || null
  btn.value = { top, left, bo, mobile: dock, existing }
  picked = text
  pickedRange = expanded.cloneRange()
  pickedPath = path.value
}
function scheduleCheck() {
  if (!raf) raf = requestAnimationFrame(check)
}
function onPointerDown(e: PointerEvent) {
  if ((e.target as Element | null)?.closest?.('.dt-selbtns, .dt-trcard')) return
  touchMode = e.pointerType === 'touch' || e.pointerType === 'pen'
  pressing = true
  if (touchMode && btn.value) {
    // 手指可能是在拖动选区两端：先不收起按钮，稍后选区真的没了再收起
    setTimeout(() => {
      const sel = window.getSelection()
      if (!sel || sel.isCollapsed) resetSelection()
      else scheduleCheck()
    }, 400)
    return
  }
  resetSelection()
}
function onTouchEnd() {
  touchMode = true
  pressing = false
  // 等系统把选区和拖动柄放稳再出现
  setTimeout(scheduleCheck, 260)
}
function onPointerUp() {
  pressing = false
  setTimeout(scheduleCheck, touchMode ? 260 : 0)
}
function onKeyUp(e: KeyboardEvent) {
  if (e.key === 'Escape') { if (card.value) closeCard(); resetSelection() }
  else scheduleCheck()
}
function onClick() {
  if (!btn.value || pickedPath !== path.value || !pickedRange?.startContainer.isConnected) { resetSelection(); return }
  if (btn.value.existing) {
    removePassage(btn.value.existing)
    flash(T('已取消划线', '已取消劃線'))
  } else {
    addPassage(path.value, title.value, reader.value?.cat || cat.value, picked, occurrenceOf(picked, pickedRange))
    flash(T('已划线收藏，可在“我的收藏”里导出', '已劃線收藏，可在“我的收藏”裡導出'))
  }
  resetSelection()
  window.getSelection()?.removeAllRanges()
  paint()
}

/* ---------- 藏文选段机器翻译 ---------- */
const card = ref<{ source: string; text: string; loading: boolean; error: string; occ: number } | null>(null)
const copied = ref<'' | 'tr' | 'both'>('')
const ERR: Record<string, [string, string]> = {
  'too-long': ['选得太长了，请少选一些（1500 字符以内）', '選得太長了，請少選一些（1500 字元以內）'],
  'upstream': ['翻译服务（MITRA）这会儿忙或没有回应，请稍后再试', '翻譯服務（MITRA）這會兒忙或沒有回應，請稍後再試'],
  'not-on-page': ['所选文字和原文核对不上，请重新选取后再试', '所選文字和原文核對不上，請重新選取後再試'],
  'not-found': ['找不到这一页的原文，请刷新页面后再试', '找不到這一頁的原文，請重新整理頁面後再試'],
  'network': ['网络连接中断了，请检查网络后再试', '網路連線中斷了，請檢查網路後再試'],
  'default': ['翻译失败，请稍后再试', '翻譯失敗，請稍後再試']
}

async function translate() {
  if (!btn.value || pickedPath !== path.value || !pickedRange?.startContainer.isConnected) { resetSelection(); return }
  const text = picked
  const range = pickedRange
  const occ = occurrenceOf(text, range)
    resetSelection()
  if (!text) return
  card.value = { source: text, text: '', loading: true, error: '', occ }
  copied.value = ''
  // The original text in the result is the automatically expanded unit.
  // Clearing the OS selection avoids its native menu covering the translation.
  window.getSelection()?.removeAllRanges()
  if (text.length > 1500) {
    card.value.loading = false
    card.value.error = T(...ERR['too-long'])
    return
  }
  await runTranslate(text)
}

// 请求一次；仅快速失败自动重试，不重复等待一次长时间的上游超时。
async function askOnce(text: string): Promise<{ ok?: boolean; text?: string; error?: string }> {
  try {
    const r = await fetch('/api/translate-text', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ path: route.path, src: reader.value?.src || '', text, lang: isTrad.value ? 'zht' : 'zh' })
    })
    const d = await r.json().catch(() => null)
    if (d) return d
    return { ok: false, error: r.status >= 500 ? 'upstream' : 'default' }
  } catch {
    return { ok: false, error: 'network' }
  }
}

async function runTranslate(text: string) {
  if (!card.value || card.value.source !== text) return
  card.value.loading = true
  card.value.error = ''
  const started = Date.now()
  const activeCard = card.value
  let d = await askOnce(text)
  if (!d.ok && (d.error === 'network' || d.error === 'upstream') &&
      Date.now() - started < 5000 && card.value === activeCard) {
    await new Promise((res) => setTimeout(res, 350))
    if (card.value !== activeCard) return
    d = await askOnce(text)
  }
  if (card.value !== activeCard) return
  if (!d.ok && d.error === 'network') {
    // 网络中断的失败服务器收不到，等网络恢复时由浏览器补报一条（不含任何读者信息）
    const report = JSON.stringify({ why: 'network', path: route.path, src: reader.value?.src || '', len: text.length, head: text.slice(0, 30) })
    const send = () => fetch('/api/translate-log', { method: 'POST', headers: { 'content-type': 'application/json' }, body: report, keepalive: true }).catch(() => {})
    if (navigator.onLine) send()
    else window.addEventListener('online', send, { once: true })
  }
  if (!card.value || card.value !== activeCard) return
  if (d.ok && d.text) card.value.text = d.text
  else card.value.error = T(...(ERR[d.error || 'default'] || ERR.default))
  card.value.loading = false
}

function retryCard() {
  if (card.value && !card.value.loading && card.value.source.length <= 1500) runTranslate(card.value.source)
}

const cardSaved = computed(() => {
  const c = card.value
  if (!c || !c.text) return false
  const k = squash(c.source)
  return passagesOf(path.value).some((p) => squash(p.text) === k && (p.occ || 0) === c.occ && p.tr === c.text)
})

function saveCard() {
  const c = card.value
  if (!c || !c.text) return
  addPassage(path.value, title.value, reader.value?.cat || cat.value, c.source, c.occ, c.text)
  flash(T('原文与译文已收藏', '原文與譯文已收藏'))
  paint()
}

// “复制译文”只复制中文译文；“连原文复制”才把藏文原文一起带上
async function copyCard(withSource = false) {
  const c = card.value
  if (!c?.text) return
  const out = withSource ? c.source + '\n' + c.text : c.text
  try { await navigator.clipboard.writeText(out) } catch {
    // 老浏览器或非安全环境：退回到隐藏文本框复制
    const ta = document.createElement('textarea')
    ta.value = out; ta.style.position = 'fixed'; ta.style.opacity = '0'
    document.body.appendChild(ta); ta.select()
    try { document.execCommand('copy') } catch {}
    ta.remove()
  }
  copied.value = withSource ? 'both' : 'tr'
  setTimeout(() => { if (copied.value) copied.value = '' }, 2000)
}

function closeCard() {
  card.value = null
  window.getSelection()?.removeAllRanges()
}

let toastTimer: any
function flash(msg: string) {
  toast.value = msg
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = ''), 2200)
}

/* ---------- 划线显示（CSS Custom Highlight API，不改动页面文字，不影响简繁切换） ---------- */
function flatten() {
  const root = document.querySelector('.vp-doc')
  const map: [Text, number][] = []
  let flat = ''
  if (!root) return { flat, map }
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  let n: Node | null
  while ((n = w.nextNode())) {
    const t = n as Text
    if (t.parentElement?.closest('.header-anchor, .dt-art')) continue
    const d = t.data
    for (let i = 0; i < d.length; i++) {
      if (/\s/.test(d[i])) continue
      flat += d[i]
      map.push([t, i])
    }
  }
  return { flat, map }
}

/** 同样的文字在文中可能出现多次（比如标题和正文），记下读者划的是第几处 */
function occurrenceOf(text: string, range: Range | null) {
  if (!range) return 0
  const { flat, map } = flatten()
  const k = squash(text)
  const at = map.findIndex(([node, i]) => range.comparePoint(node, i) >= 0)
  if (at < 0) return 0
  let occ = 0
  let i = flat.indexOf(k)
  while (i >= 0 && i < at) { occ++; i = flat.indexOf(k, i + 1) }
  return i === at ? occ : 0
}

function rangesFor(texts: { id: string; text: string; occ?: number }[]) {
  const out = new Map<string, Range>()
  if (!texts.length) return out
  const { flat, map } = flatten()
  for (const p of texts) {
    const k = squash(p.text)
    if (!k) continue
    let at = flat.indexOf(k)
    for (let c = 0; c < (p.occ || 0) && at >= 0; c++) {
      const nx = flat.indexOf(k, at + 1)
      at = nx
    }
    if (at < 0) continue
    const [sn, so] = map[at]
    const [en, eo] = map[at + k.length - 1]
    const r = document.createRange()
    r.setStart(sn, so)
    r.setEnd(en, eo + 1)
    out.set(p.id, r)
  }
  return out
}

function paint() {
  const H = (window as any).Highlight
  const reg = (CSS as any).highlights
  if (!H || !reg) return
  if (!isArticle.value) { reg.delete('dt-saved'); return }
  const ranges = rangesFor(passagesOf(path.value))
  reg.set('dt-saved', new H(...ranges.values()))
}
const repaintSoon = () => nextTick(() => setTimeout(paint, 120))

/** 从收藏页点“回到原文”时，地址带 #dt-p=编号，滚动到那一段 */
function jumpIfAsked() {
  const m = location.hash.match(/^#dt-p=([\w]+)/)
  if (!m) return
  if (rel.value.endsWith('read.md') && !reader.value) return   // 原典阅读页：等正文载入后再跳
  const p = passages.value.find((x) => x.id === m[1])
  history.replaceState(null, '', location.pathname + location.search)
  if (!p) return
  setTimeout(() => {
    const r = rangesFor([p]).get(p.id)
    const el = r?.startContainer.parentElement
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    else flash(T('原文已修订，找不到这一段了', '原文已修訂，找不到這一段了'))
  }, 300)
}

function onDragStartLink(e: DragEvent) {
  if (!isArticle.value) return
  const a = (e.target as Element | null)?.closest?.('.vp-doc a')
  if (a) a.setAttribute('draggable', 'false')
}
// 在链接上拖选篇名后松开鼠标，浏览器还会发出一次“点击”，VitePress 会据此跳页。
// 这一次点击之前先把链接地址暂时摘下，点击过后再放回：选中的文字留在原处，可以翻译、复制。
let pressedLink: Element | null = null
function holdLinkIfSelecting(e: PointerEvent) {
  const down = pressedLink
  pressedLink = null
  if (!isArticle.value || e.pointerType === 'touch') return
  const sel = window.getSelection()
  if (!sel || sel.isCollapsed || !sel.toString().trim()) return
  const links = new Set<Element>()
  const up = (e.target as Element | null)?.closest?.('.vp-doc a[href], .vp-doc summary')
  if (up) links.add(up)
  if (down) links.add(down)
  for (const a of links) {
    if (a.tagName === 'SUMMARY') {
      const stop = (ev: Event) => ev.preventDefault()
      a.addEventListener('click', stop, { once: true, capture: true })
      setTimeout(() => a.removeEventListener('click', stop, true), 400)
      continue
    }
    const href = a.getAttribute('href')
    if (href === null) continue
    a.removeAttribute('href')
    setTimeout(() => a.setAttribute('href', href), 300)
  }
}
function notePressedLink(e: PointerEvent) {
  pressedLink = (e.target as Element | null)?.closest?.('.vp-doc a[href], .vp-doc summary') || null
}
function markLinksSelectable() {
  if (!isArticle.value) return
  document.querySelectorAll('.vp-doc a').forEach((a) => a.setAttribute('draggable', 'false'))
}

onMounted(() => {
  document.addEventListener('dragstart', onDragStartLink, true)
  document.addEventListener('pointerdown', notePressedLink, true)
  document.addEventListener('pointerup', holdLinkIfSelecting, true)
  nextTick(markLinksSelectable)
  watchScript()
  loadPassages()
  window.addEventListener('dt-reader', onReader)
  touchMode = window.matchMedia('(pointer: coarse)').matches
  document.addEventListener('selectionchange', scheduleCheck)
  document.addEventListener('pointerup', onPointerUp)
  document.addEventListener('pointercancel', onPointerUp)
  document.addEventListener('pointerdown', onPointerDown)
  document.addEventListener('touchend', onTouchEnd, { passive: true })
  document.addEventListener('keyup', onKeyUp)
  document.addEventListener('contextmenu', scheduleCheck)
  window.addEventListener('resize', scheduleCheck)
  window.addEventListener('scroll', scheduleCheck, { passive: true })
  repaintSoon()
  jumpIfAsked()
})
onBeforeUnmount(() => {
  document.removeEventListener('dragstart', onDragStartLink, true)
  document.removeEventListener('pointerdown', notePressedLink, true)
  document.removeEventListener('pointerup', holdLinkIfSelecting, true)
  window.removeEventListener('dt-reader', onReader)
  document.removeEventListener('selectionchange', scheduleCheck)
  document.removeEventListener('pointerup', onPointerUp)
  document.removeEventListener('pointercancel', onPointerUp)
  document.removeEventListener('pointerdown', onPointerDown)
  document.removeEventListener('touchend', onTouchEnd)
  document.removeEventListener('keyup', onKeyUp)
  document.removeEventListener('contextmenu', scheduleCheck)
  window.removeEventListener('resize', scheduleCheck)
  window.removeEventListener('scroll', scheduleCheck)
  resetSelection()
})
watch(() => route.path, () => { reader.value = null; nextTick(() => setTimeout(markLinksSelectable, 50)) })
watch(path, () => { resetSelection(); card.value = null; repaintSoon(); setTimeout(jumpIfAsked, 200) }, { flush: 'sync' })
watch(isTrad, () => setTimeout(paint, 300))   // 简繁切换后文字变了，重新找一次
watch(passages, repaintSoon, { deep: true })
</script>

<template>
  <Teleport to="body">
    <div
      v-if="btn"
      class="dt-selbtns"
      :class="{ mobile: btn.mobile }"
      :style="{ top: btn.top + 'px', left: btn.left + 'px' }"
      @pointerdown.prevent
      @mousedown.prevent
    >
      <button v-if="btn.bo" class="dt-selbtn" type="button" @click="translate">
        <i class="dt-ico ico-translate" aria-hidden="true"></i>
        <span>{{ T('机器翻译', '機器翻譯') }}</span>
      </button>
      <button class="dt-selbtn" :class="{ on: btn.existing }" type="button" @click="onClick">
        <i class="dt-ico" :class="btn.existing ? 'ico-unmark' : 'ico-mark'" aria-hidden="true"></i>
        <span>{{ btn.existing ? T('取消划线', '取消劃線') : T('划线收藏', '劃線收藏') }}</span>
      </button>
    </div>

    <transition name="dt-fade">
      <div v-if="card" class="dt-trmask" @click="closeCard"></div>
    </transition>
    <transition name="dt-fade">
      <section v-if="card" class="dt-trcard" role="dialog" :aria-label="T('机器翻译', '機器翻譯')">
        <!-- 顶栏固定在卡片上方，内容再长也不会把“关闭”卷走 -->
        <header class="dt-trhead">
          <span class="dt-trtitle">{{ T('机器翻译', '機器翻譯') }}</span>
          <button class="dt-trclose" type="button" :title="T('关闭（Esc）', '關閉（Esc）')" @click="closeCard">
            <span aria-hidden="true">×</span>{{ T('关闭', '關閉') }}
          </button>
        </header>
        <p class="dt-trsrc dt-bo notranslate" translate="no">{{ card.source }}</p>
        <p v-if="card.loading" class="dt-trwait">{{ T('正在翻译……（长句可能要几十秒，请稍候）', '正在翻譯……（長句可能要幾十秒，請稍候）') }}</p>
        <p v-else-if="card.error" class="dt-trerr">{{ card.error }}
          <button v-if="card.source.length <= 1500" class="dt-tool dt-retry" type="button" @click="retryCard">{{ T('再试一次', '再試一次') }}</button>
        </p>
        <template v-else>
          <p class="dt-trout">{{ card.text }}</p>
          <div class="dt-trops">
            <span class="dt-trnote">{{ T('机器翻译，仅供参考 · Dharmamitra / MITRA', '機器翻譯，僅供參考 · Dharmamitra / MITRA') }}</span>
            <button class="dt-tool small primary" type="button" @click="copyCard(false)">{{ copied === 'tr' ? T('已复制', '已複製') : T('复制译文', '複製譯文') }}</button>
            <button class="dt-tool small" type="button" @click="copyCard(true)">{{ copied === 'both' ? T('已复制', '已複製') : T('连原文复制', '連原文複製') }}</button>
            <button class="dt-tool small" type="button" :disabled="cardSaved" @click="saveCard">
              {{ cardSaved ? T('已收藏', '已收藏') : T('收藏原文与译文', '收藏原文與譯文') }}
            </button>
          </div>
        </template>
      </section>
    </transition>

    <transition name="dt-fade">
      <div v-if="toast" class="dt-toast">
        {{ toast }}
        <a v-if="!btn" :href="withBase('/saved')">{{ T('查看', '查看') }}</a>
      </div>
    </transition>
  </Teleport>
</template>
