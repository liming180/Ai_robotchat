<script setup lang="ts">
/**
 * 过渡转发壳：在后续批次页面迁到 shell/AppShell 之前，保留旧导入路径兼容。
 */
import ShellSiteFooter from '@/components/shell/SiteFooter.vue'

withDefaults(
  defineProps<{
    note?: string
    tone?: 'light' | 'dark'
  }>(),
  {
    note: '对话内容仅你可见',
    tone: 'light',
  },
)
</script>

<template>
  <ShellSiteFooter :note="note" :tone="tone" />
</template>
