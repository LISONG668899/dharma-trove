<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { watchScript, T } from '../saved'
const visible = ref(false)
const update = () => { visible.value = window.scrollY > Math.max(500, window.innerHeight * .85) }
function goTop() {
  window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}
onMounted(() => { watchScript(); update(); window.addEventListener('scroll', update, { passive: true }); window.addEventListener('resize', update) })
onUnmounted(() => { window.removeEventListener('scroll', update); window.removeEventListener('resize', update) })
</script>
<template>
  <Transition name="dt-fade">
    <button v-if="visible" class="dt-reader-top" :title="T('返回顶部','返回頂部')" :aria-label="T('返回顶部','返回頂部')" @click="goTop">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V6m-6 6 6-6 6 6"/></svg>
    </button>
  </Transition>
</template>
