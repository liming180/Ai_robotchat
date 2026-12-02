<script setup lang="ts">
/**
 * BaseChip —— 筛选 / 状态切换芯片
 *
 * 对齐原型 base.css `.chip`，用 `aria-pressed` 表示选中态，不用额外的 active class。
 */
withDefaults(
  defineProps<{
    pressed?: boolean
    disabled?: boolean
    count?: number
  }>(),
  {
    pressed: false,
    disabled: false,
    count: undefined,
  },
)
</script>

<template>
  <button
    type="button"
    class="chip"
    :aria-pressed="pressed"
    :disabled="disabled"
  >
    <slot />
    <span v-if="count !== undefined" class="chip__n">{{ count }}</span>
  </button>
</template>

<style scoped>
.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 40px;
  padding: 0 var(--sp-4);
  border: 1px solid transparent;
  border-radius: var(--r-sm);
  background: transparent;
  font-size: var(--fs-sm);
  color: var(--muted);
  cursor: pointer;
  transition: color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.chip:hover:not(:disabled) {
  color: var(--text-strong);
  background: var(--bg-hover);
}

.chip[aria-pressed='true'] {
  color: var(--on-ink);
  background: var(--ink);
  font-weight: 500;
}

.chip:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.chip__n {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  font-variant-numeric: tabular-nums;
}

.chip[aria-pressed='true'] .chip__n {
  color: var(--on-ink);
  opacity: 0.65;
}
</style>
