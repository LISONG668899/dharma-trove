// Tibetan shad-family punctuation, including gter-tsheg, delimits reading units.
// A shad is not always a grammatical full stop; never discard the selected text.
const SHAD = /[\u0F0D-\u0F12\u0F14]/
const SPACE = /\s/
// 硬边界（篇名所在位置）：扩句到这里为止，本身不算进句子
const HARD = '\u0000'

export function sentenceBounds(text: string, start: number, end: number): [number, number] {
  let a = start
  while (a > 0 && !SHAD.test(text[a - 1]) && text[a - 1] !== HARD) a--
  while (a < start && SPACE.test(text[a])) a++

  let b = end
  let last = end
  while (last > start && SPACE.test(text[last - 1])) last--
  if (last === start || !SHAD.test(text[last - 1])) {
    while (b < text.length && !SHAD.test(text[b]) && text[b] !== HARD) b++
    if (b < text.length && text[b] !== HARD) b++
  }
  // Paired shads often have a non-breaking space between them.
  // Include the whole cluster, but not the first word of the next unit.
  while (b < text.length) {
    let next = b
    while (next < text.length && SPACE.test(text[next])) next++
    if (next >= text.length || !SHAD.test(text[next])) break
    b = next + 1
  }
  return [a, b]
}

const BLOCK = '.dt-bo, p, h1, h2, h3, h4, li, blockquote, td'

function blockOf(node: Node, root: Element): Element | null {
  const el = node.nodeType === 1 ? node as Element : node.parentElement
  const b = el?.closest(BLOCK)
  return b && root.contains(b) ? b : null
}

function offsetIn(block: Element, node: Node, off: number) {
  const range = document.createRange()
  range.setStart(block, 0)
  range.setEnd(node, off)
  return range.toString().length
}

function pointAt(block: Element, offset: number): [Node, number] {
  const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT)
  let node: Node | null
  let left = offset
  let last: Node | null = null
  while ((node = walker.nextNode())) {
    const length = (node as Text).data.length
    if (left <= length) return [node, left]
    left -= length
    last = node
  }
  return last ? [last, (last as Text).data.length] : [block, 0]
}

// 阅读页里每篇开头的藏汉篇名（.dt-art）是真文字，但不属于经文正文：
// 扩句时把篇名当作断句处，免得开头第一句连上篇名，送去服务器核对时对不上原文。
const TITLE = '.dt-art'
function inTitle(node: Node) {
  const el = node.nodeType === 1 ? node as Element : node.parentElement
  return !!el?.closest(TITLE)
}
function flatText(block: Element) {
  if (!block.matches('.dt-reader-body')) return block.textContent || ''
  const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT)
  let out = ''
  let node: Node | null
  while ((node = walker.nextNode())) {
    const d = (node as Text).data
    out += inTitle(node) ? HARD.repeat(d.length) : d
  }
  return out
}

/** Expand across printed-page boundaries within the current reader segment. */
export function expandTibetanRange(range: Range, root: Element): Range {
  const readerBody = root.matches('.dt-reader-body') ? root : root.querySelector('.dt-reader-body')
  const inReader = readerBody && readerBody.contains(range.startContainer) && readerBody.contains(range.endContainer)
  // 选区起点或终点落在篇名里：只在那一行篇名内扩句
  const startBlock = inReader && !inTitle(range.startContainer) ? readerBody : blockOf(range.startContainer, root)
  const endBlock = inReader && !inTitle(range.endContainer) ? readerBody : blockOf(range.endContainer, root)
  if (!startBlock || !endBlock) return range
  const startText = flatText(startBlock)
  const endText = flatText(endBlock)
  const start = offsetIn(startBlock, range.startContainer, range.startOffset)
  const end = offsetIn(endBlock, range.endContainer, range.endOffset)
  const [a, b] = startBlock === endBlock
    ? sentenceBounds(startText, start, end)
    : [sentenceBounds(startText, start, startText.length)[0], sentenceBounds(endText, 0, end)[1]]
  const [sn, so] = pointAt(startBlock, a)
  const [en, eo] = pointAt(endBlock, b)
  const expanded = document.createRange()
  expanded.setStart(sn, so)
  expanded.setEnd(en, eo)
  return expanded.collapsed ? range : expanded
}
