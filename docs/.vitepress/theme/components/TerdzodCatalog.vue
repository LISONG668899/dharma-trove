<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, nextTick } from 'vue'
import { withBase } from 'vitepress'
import { T, watchScript } from '../saved'

interface RecordEntry { t: string; title: string; volume: number; edition?: string; bo?: string; zh?: string }
const records = ref<RecordEntry[]>([])
const volume = ref(0)
const loading = ref(true)
const error = ref(false)
const entries = computed(() => records.value.filter(e => e.volume === volume.value))
const valid = computed(() => Number.isInteger(volume.value) && volume.value >= 1 && volume.value <= 54)
const volumeBo = computed(() => 'པོད་' + String(volume.value).replace(/[0-9]/g, d => '༠༡༢༣༤༥༦༧༨༩'[Number(d)]) + '།')
async function load() {
  loading.value = true
  error.value = false
  try {
    const r = await fetch(withBase('/canon/rinchen-terdzod/catalog.json'))
    if (!r.ok) throw new Error('catalog HTTP ' + r.status)
    const data = await r.json()
    if (!Array.isArray(data)) throw new Error('invalid catalog')
    records.value = data.filter((e: RecordEntry) => e.edition === '雪谦录入本' && Number.isInteger(e.volume) && typeof e.title === 'string' && typeof e.t === 'string')
    if (!entries.value.length) throw new Error('empty volume')
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
}
function readVolume() {
  volume.value = Number(new URLSearchParams(location.search).get('v'))
  if (valid.value) {
    if (records.value.length && entries.value.length) { error.value = false; loading.value = false }
    else load()
  } else loading.value = false
}
function volumeLink(n: number) { return withBase('/大宝伏藏/volume?v=' + n) }
function goVolume(n: number) {
  history.pushState(null, '', volumeLink(n))
  readVolume()
  nextTick(() => window.scrollTo({ top: 0 }))
}
onMounted(() => { watchScript(); readVolume(); window.addEventListener('popstate', readVolume) })
onBeforeUnmount(() => window.removeEventListener('popstate', readVolume))
</script>

<template>
  <div class="dt-volume-catalog" data-script-managed>
    <p class="dt-crumb"><a :href="withBase('/大宝伏藏/')">{{ T('大宝伏藏', '大寶伏藏') }}</a><template v-if="valid"> · {{ T('雪谦录入本', '雪謙錄入本') }}</template></p>
    <template v-if="valid">
      <h1>第 {{ volume }} 卷</h1>
      <p class="dt-bo-title notranslate" lang="bo" translate="no">{{ volumeBo }}</p>
      <p v-if="loading" class="dt-catalog-status">{{ T('目录载入中……', '目錄載入中……') }}</p>
      <p v-else-if="error" class="dt-catalog-status">{{ T('本卷目录暂时无法加载。', '本卷目錄暫時無法載入。') }} <button class="dt-tool" type="button" @click="load">{{ T('重试', '重試') }}</button></p>
      <template v-else>
        <p class="dt-catalog-status">{{ T('共', '共') }} {{ entries.length }} {{ T('条 · 藏文为底本题名（无题名者录首句），中文篇名为本站所译，仅供检索参考', '條 · 藏文為底本題名（無題名者錄首句），中文篇名為本站所譯，僅供檢索參考') }}</p>
        <ol class="dt-texts dt-volume-texts notranslate" translate="no">
          <li v-for="entry in entries" :key="entry.t">
            <a :href="withBase('/大宝伏藏/read?t=' + encodeURIComponent(entry.t) + '&p=1')"><span class="dt-bo" lang="bo">{{ entry.bo || entry.title }}</span><span v-if="entry.zh" class="zh">{{ entry.zh }}</span></a>
          </li>
        </ol>
      </template>
      <nav class="dt-reader-nav" :aria-label="T('卷次导航', '卷次導覽')">
        <a v-if="volume > 1" class="dt-tool" :href="volumeLink(volume - 1)" @click.prevent="goVolume(volume - 1)">‹ {{ T('上一卷', '上一卷') }}</a>
        <span v-else></span>
        <a :href="withBase('/大宝伏藏/')">{{ T('全部卷次', '全部卷次') }}</a>
        <a v-if="volume < 54" class="dt-tool" :href="volumeLink(volume + 1)" @click.prevent="goVolume(volume + 1)">{{ T('下一卷', '下一卷') }} ›</a>
        <span v-else></span>
      </nav>
    </template>
    <p v-else-if="!loading" class="dt-catalog-status">{{ T('请从卷次目录选择阅读。', '請從卷次目錄選擇閱讀。') }}</p>
  </div>
</template>
