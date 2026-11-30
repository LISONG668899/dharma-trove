<script setup lang="ts">
import { preserveRareGlyphs } from '../hanScript'
import { computed, onMounted, ref } from 'vue'
import { withBase } from 'vitepress'
import { T, watchScript, isTrad } from '../saved'
const props = defineProps<{ group?: string }>()
type Entry = { t: string; title: string; by: string; juan: string; sec: string; sourceCode?: string }
const rows = ref<Entry[]>([])
const query = ref('')
const error = ref(false)
const ready = ref(false)
let toSimple = (s: string) => s
const display = (s: string) => isTrad.value ? s : toSimple(s || '')
const sectionRows = computed(() => rows.value.filter(e => !props.group || e.t.startsWith(props.group)))
const filtered = computed(() => sectionRows.value.filter(e => toSimple(e.t + e.title + e.by).includes(toSimple(query.value.trim()))))
const groups = [{ key: 'A', name: '正藏', trad: '正藏' }, { key: 'B', name: '续藏', trad: '續藏' }]
async function load() {
  ready.value = false
  error.value = false
  try {
    const [r, OpenCC] = await Promise.all([fetch(withBase('/canon/jiaxing/catalog.json')), import('opencc-js')])
    if (!r.ok) throw Error('catalog')
    toSimple = preserveRareGlyphs(OpenCC.Converter({ from: 'tw', to: 'cn' }))
    const data = await r.json()
    if (!Array.isArray(data)) throw Error('catalog')
    rows.value = data
  } catch { error.value = true }
  finally { ready.value = true }
}
onMounted(() => { watchScript(); load() })
</script>
<template>
  <div data-script-managed>
    <p v-if="error">{{ T('目录暂时无法加载。', '目錄暫時無法載入。') }} <button type="button" class="dt-tool" @click="load">{{ T('重试', '重試') }}</button></p>
    <p v-else-if="!ready">{{ T('载入目录……', '載入目錄……') }}</p>
    <template v-else-if="!group">
      <div class="dt-secgrid dt-secgrid-2">
        <a v-for="g in groups" :key="g.key" class="dt-secbtn dt-secbtn-zh" :href="withBase('/嘉兴藏/' + g.name)">
          <span class="dt-sec-zh">{{ T(g.name, g.trad) }}</span>
          <span class="dt-sec-n">{{ rows.filter(e => e.t.startsWith(g.key)).length }} {{ T('部', '部') }}</span>
        </a>
      </div>
    </template>
    <template v-else>
      <p class="dt-ql-sub">{{ T('共', '共') }} {{ sectionRows.length }} {{ T('部 · 按 CBETA 经号排列', '部 · 按 CBETA 經號排列') }}</p>
      <input v-model="query" :placeholder="T('检索经名、经号或作者', '檢索經名、經號或作者')" :aria-label="T('检索经名、经号或作者', '檢索經名、經號或作者')" class="dt-jx-search">
      <p v-if="!filtered.length" class="dt-catalog-status">{{ T('没有符合条件的经目。', '沒有符合條件的經目。') }}</p>
      <ol v-else class="dt-texts dt-ql-texts">
        <li v-for="e in filtered" :key="e.t">
          <a :href="withBase('/嘉兴藏/read?t=' + encodeURIComponent(e.t) + '&p=1')">{{ display(e.title) }}</a>
          <span class="dt-ql-no">{{ e.t }}</span>
          <span class="dt-ql-meta">{{ display(e.juan) }} {{ display(e.by) }}<template v-if="e.sourceCode"> · CBETA {{ e.sourceCode }}</template></span>
        </li>
      </ol>
    </template>
  </div>
</template>
<style scoped>
.dt-jx-search { width: 100%; padding: 10px 12px; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); }
</style>
