<script lang="ts">
let glyphMapPromise: Promise<Record<string,string>> | undefined
</script>
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { withBase } from 'vitepress'
const props = defineProps<{ text: string }>()
const failed = ref(new Set<string>())
const direct = ref<Record<string,string>>({})
watch(() => props.text, async text => {
  if (typeof window === 'undefined' || !/[\u{20000}-\u{323AF}]/u.test(text)) return
  glyphMapPromise ||= fetch(withBase('/gaiji/direct.json')).then(r => r.ok ? r.json() : {}).catch(() => ({}))
  direct.value = await glyphMapPromise
}, { immediate: true })
const parts = computed(() => {
  const out: { text: string; id?: string; note?: boolean }[] = []
  const pattern = /⟪([^⟫]*)⟫|⟦(CB\d{5,6}|(?:SD|RJ)-[0-9A-F]{4})\|([^⟧]*)⟧/g
  let at = 0
  for (const m of props.text.matchAll(pattern)) {
    const i = m.index ?? 0
    if (i > at) out.push({text: props.text.slice(at, i)})
    out.push(m[1] !== undefined ? {text: m[1], note: true} : {text: m[3], id: m[2]})
    at = i + m[0].length
  }
  if (at < props.text.length) out.push({text: props.text.slice(at)})
  return out.flatMap(p => {
    if (p.note || p.id || !Object.keys(direct.value).length) return [p]
    const result: {text: string; id?: string; note?: boolean}[] = []
    let plain = ''
    for (const c of p.text) {
      const id = direct.value[c]
      if (!id) { plain += c; continue }
      if (plain) { result.push({text: plain}); plain = '' }
      result.push({text: c, id})
    }
    if (plain) result.push({text: plain})
    return result
  })
})
</script>
<template><template v-for="(p,i) in parts" :key="i"><span v-if="p.note" class="dt-inline-note">（<GaijiText :text="p.text" />）</span><template v-else-if="!p.id">{{ p.text }}</template><span v-else class="dt-gaiji" :title="p.id + ' · ' + p.text"><img v-if="!failed.has(p.id)" class="dt-gaiji-image" :src="withBase('/gaiji/' + p.id + '.gif')" :alt="p.text" @error="failed.add(p.id)" /><span v-else class="dt-gaiji-fallback">{{ p.text }}</span></span></template></template>
