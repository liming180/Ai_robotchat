<script setup lang="ts">
/**
 * 过渡转发壳：在后续批次页面迁到 shell/AppShell 之前，保留旧导入路径兼容。
 */
import ShellTopBar from '@/components/shell/TopBar.vue'

withDefaults(
  defineProps<{
    sticky?: boolean
    minimal?: boolean
  }>(),
  {
    sticky: true,
    minimal: false,
  },
)
</script>

<template>
  <ShellTopBar :sticky="sticky" :minimal="minimal" />
</template>
