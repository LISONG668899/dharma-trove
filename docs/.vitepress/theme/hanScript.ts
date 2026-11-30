// Keep source rare glyphs and reject newly generated rare forms from OpenCC.
// Example: 嚧 -> 𠰷 can become a blank box even with the CBETA font.
type Converter = (text: string) => string
const outsideBasic = (c: string) => {
  const n = c.codePointAt(0) || 0
  return (n >= 0x3400 && n <= 0x4DBF) ||
    (n >= 0xF900 && n <= 0xFAFF) ||
    (n >= 0x20000 && n <= 0x323AF) ||
    (n >= 0xE000 && n <= 0xF8FF) ||
    (n >= 0xF0000 && n <= 0x10FFFD) || n === 0xFFFD
}

export function preserveRareGlyphs(convert: Converter): Converter {
  const cache = new Map<string, {text: string; protect: boolean}>()
  const safeChar = (c: string) => {
    const previous = cache.get(c)
    if (previous) return previous
    const converted = outsideBasic(c) ? c : convert(c)
    const protect = outsideBasic(c) || [...converted].some(outsideBasic)
    const result = {text: protect ? c : converted, protect}
    cache.set(c, result)
    return result
  }
  const safeRun = (text: string) => {
    if (!text) return ''
    const converted = convert(text)
    return [...converted].some(outsideBasic) ? [...text].map(c => safeChar(c).text).join('') : converted
  }
  return (text: string) => {
    return text.split(/(⟦(?:CB\d{5,6}|(?:SD|RJ)-[0-9A-F]{4})\|[^⟧]*⟧)/g).map(segment => {
      if (segment.startsWith('⟦') && segment.endsWith('⟧')) return segment
      const converted = convert(segment)
      if (![...segment].some(outsideBasic) && ![...converted].some(outsideBasic)) return converted
      let result = '', run = ''
      for (const c of segment) {
        if (safeChar(c).protect) {
          result += safeRun(run) + c
          run = ''
        } else run += c
      }
      return result + safeRun(run)
    }).join('')
  }
}
