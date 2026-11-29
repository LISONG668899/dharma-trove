<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { withBase } from 'vitepress'
type Entry = { t: string; title: string; by: string; juan: string; sec: string }
const rows = ref<Entry[]>([])
const query = ref('')
const error = ref(false)
const ready = ref(false)
const filtered = computed(() => rows.value.filter(e => (e.t + e.title + e.by).includes(query.value.trim())))
onMounted(async () => {
  try {
    const r = await fetch(withBase('/canon/jiaxing/catalog.json'))
    if (!r.ok) throw Error('catalog')
    rows.value = await r.json()
  } catch { error.value = true }
  finally { ready.value = true }
})
</script>
<template>
  <p v-if="error">目录加载失败，请刷新页面重试。</p>
  <p v-else-if="!ready">载入目录……</p>
  <template v-else>
    <p class="dt-ql-sub">共 {{ rows.length }} 部 · 按 CBETA 经号排列</p>
    <input v-model="query" placeholder="检索经名、经号或作者" aria-label="检索经名、经号或作者" class="dt-jx-search">
    <ol class="dt-texts dt-ql-texts">
      <li v-for="e in filtered" :key="e.t">
        <a :href="withBase('/嘉兴藏/read?t=' + encodeURIComponent(e.t) + '&p=1')">{{ e.title }}</a>
        <span class="dt-ql-no">{{ e.t }}</span>
        <span class="dt-ql-meta">{{ e.juan }} {{ e.by }}</span>
      </li>
    </ol>
  </template>
</template>
<style scoped>
.dt-jx-search { width: 100%; padding: 10px 12px; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); }
</style>
