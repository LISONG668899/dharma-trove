<script setup lang="ts">
// 右下角“返回顶部”（滚动到一屏以下才出现）；左下角“返回上一页”（首页以外常驻）。
// 左下角返回旁边再放一个“主页”（首页以外常驻）。
// 返回放左、回顶放右：与浏览器工具栏“后退在左”的习惯一致，回顶按钮仍在右手拇指最顺手的位置。
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter, withBase } from 'vitepress'
import { watchScript, T } from '../saved'
const route = useRoute()
const router = useRouter()
const visible = ref(false)
const update = () => { visible.value = window.scrollY > Math.max(500, window.innerHeight * .85) }
function goTop() {
  window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}
const isHome = computed(() => route.path === withBase('/') || route.path === withBase('/index.html'))
// 本站内是否走过页面：走过就用浏览器后退（保留原来的滚动位置）；直接打开的页面则回到上一级目录
const stack: string[] = []
let popped = false
const here = () => location.pathname + location.search
function goBack() {
  if (stack.length > 1) { history.back(); return }
  const p = decodeURI(route.path).replace(/\.html$/, '').replace(/\/$/, '')
  const parent = /\/read$/.test(p) ? p.replace(/\/read$/, '/') : p.replace(/\/[^/]*$/, '/')
  router.go(withBase(parent || '/'))
}
onMounted(() => {
  watchScript(); update()
  window.addEventListener('scroll', update, { passive: true }); window.addEventListener('resize', update)
  stack.push(here())
  const prev = router.onAfterRouteChange
  router.onAfterRouteChange = (to: string) => {
    const u = here()
    if (popped && stack.length > 1 && stack[stack.length - 2] === u) stack.pop()
    else if (stack[stack.length - 1] !== u) stack.push(u)
    popped = false
    return prev?.(to)
  }
  window.addEventListener('popstate', () => { popped = true })
})
onUnmounted(() => { window.removeEventListener('scroll', update); window.removeEventListener('resize', update) })
</script>
<template>
  <Transition name="dt-fade">
    <button v-if="!isHome" class="dt-reader-top dt-reader-back" :title="T('返回','返回')" :aria-label="T('返回上一页','返回上一頁')" @click="goBack">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H6m6-6-6 6 6 6"/></svg>
    </button>
  </Transition>
  <Transition name="dt-fade">
    <a v-if="!isHome" class="dt-reader-top dt-reader-home" :href="withBase('/')" :title="T('主页','主頁')" :aria-label="T('回到主页','回到主頁')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10.5 12 4l8 6.5"/><path d="M6 9v10.5h4.5v-5h3v5H18V9"/></svg>
    </a>
  </Transition>
  <Transition name="dt-fade">
    <button v-if="visible" class="dt-reader-top" :title="T('返回顶部','返回頂部')" :aria-label="T('返回顶部','返回頂部')" @click="goTop">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V6m-6 6 6-6 6 6"/></svg>
    </button>
  </Transition>
</template>
