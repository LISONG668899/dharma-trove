<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { withBase } from 'vitepress'

interface RecordEntry { t: string; title: string; volume: number; edition?: string }
const records = ref<RecordEntry[]>([])
const volume = ref(1)
const loading = ref(true)
const error = ref(false)
const entries = computed(() => records.value.filter(e => e.volume === volume.value))
const counts = computed(() => records.value.reduce<Record<number, number>>((a, e) => {
  a[e.volume] = (a[e.volume] || 0) + 1
  return a
}, {}))
async function load() {
  loading.value = true
  error.value = false
  try {
    const r = await fetch(withBase('/canon/rinchen-terdzod/catalog.json'))
    if (!r.ok) throw new Error('catalog HTTP ' + r.status)
    const data = await r.json()
    if (!Array.isArray(data)) throw new Error('invalid catalog')
    records.value = data.filter((e: RecordEntry) => e.edition === '雪谦录入本')
    if (records.value.length !== 3093) throw new Error('incomplete catalog')
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>

<template>
  <div class="rtz-catalog">
    <p v-if="loading">目录载入中……</p>
    <p v-else-if="error">目录暂时无法加载。<button class="dt-tool" type="button" @click="load">重试</button></p>
    <template v-else>
      <label class="rtz-selector">选择卷次
        <select v-model.number="volume">
          <option v-for="n in 54" :key="n" :value="n">第 {{ n }} 卷（{{ counts[n] || 0 }} 条）</option>
        </select>
      </label>
      <p class="rtz-caption">底本题名／首句 · 第 {{ volume }} 卷 · {{ entries.length }} 条文献记录</p>
      <ol class="rtz-records">
        <li v-for="entry in entries" :key="entry.t">
          <a :href="withBase('/大宝伏藏/read?t=' + encodeURIComponent(entry.t) + '&p=1')" class="dt-bo notranslate" lang="bo" translate="no">{{ entry.title }}</a>
          <small>{{ entry.t }}</small>
        </li>
      </ol>
    </template>
  </div>
</template>

<style scoped>
.rtz-selector { display: flex; align-items: center; flex-wrap: wrap; gap: .75rem; color: var(--vp-c-text-2); }
.rtz-selector select { max-width: 100%; padding: .5rem .75rem; border: 1px solid var(--vp-c-divider); border-radius: 6px; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); }
.rtz-caption { font-size: .85rem; color: var(--vp-c-text-2); }
.rtz-records { padding-left: 1.6rem; }
.rtz-records li { padding: .55rem 0; border-bottom: 1px solid var(--vp-c-divider); }
.rtz-records a { display: block; overflow-wrap: anywhere; line-height: 1.9; }
.rtz-records small { display: block; color: var(--vp-c-text-3); font-size: .75rem; }
</style>
