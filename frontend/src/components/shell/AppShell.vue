<script setup lang="ts">
/**
 * AppShell —— 常规页面公共壳层
 *
 * 包含 TopBar + 主内容容器 `.shell` + SiteFooter。
 * `width="wide"` 用于不需要 max-width 约束的全宽排版。
 */
import TopBar from '@/components/shell/TopBar.vue'
import SiteFooter from '@/components/shell/SiteFooter.vue'

withDefaults(
  defineProps<{
    width?: 'normal' | 'wide'
    footerNote?: string
  }>(),
  {
    width: 'normal',
    footerNote: '对话内容仅你可见',
  },
)
</script>

<template>
  <div class="nova app-shell">
    <TopBar />
    <main :class="width === 'wide' ? 'app-shell__wide' : 'shell'">
      <slot />
    </main>
    <SiteFooter :note="footerNote" />
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.app-shell > main {
  flex: 1 0 auto;
  width: 100%;
}

.app-shell__wide {
  width: 100%;
}
</style>
