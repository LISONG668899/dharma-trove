<script setup lang="ts">
import { useData, withBase } from 'vitepress'
defineProps<{ kind: 'home' | 'about' | 'appearance' }>()
const { isDark } = useData()
</script>
<template>
  <a v-if="kind === 'home'" class="dt-nav-action dt-home" :href="withBase('/')" title="主页" aria-label="主页">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9v11h5v-5.5h3V20h5V9"/></svg>
    <span>主页</span>
  </a>
  <a v-else-if="kind === 'about'" class="dt-nav-action dt-about" :href="withBase('/about')" title="关于我们" aria-label="关于我们">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="7.5" r="3.5"/><path d="M2.5 20v-1.2A4.8 4.8 0 0 1 7.3 14h3.4a4.8 4.8 0 0 1 4.8 4.8V20"/><path d="M15.5 4.3a3.5 3.5 0 0 1 0 6.4"/><path d="M18.2 14.3a4.8 4.8 0 0 1 3.3 4.5V20"/></svg>
    <span>关于我们</span>
  </a>
  <button v-else class="dt-nav-action dt-appearance" :title="isDark ? '切换浅色模式' : '切换深色模式'" :aria-label="isDark ? '切换浅色模式' : '切换深色模式'" :aria-pressed="isDark" @click="isDark = !isDark">
    <svg v-if="isDark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg>
    <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 15.2A9 9 0 0 1 8.8 3.5 9 9 0 1 0 20.5 15.2Z"/></svg>
  </button>
</template>
