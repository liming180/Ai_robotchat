<script setup lang="ts">
/**
 * BaseButton —— 统一按钮原语
 *
 * 对齐原型 base.css `.btn` 与 4 个变体（primary / ink / ghost / quiet）+ 2 档尺寸（md / sm）。
 */
withDefaults(
  defineProps<{
    /** 视觉风格：primary 珊瑚强调 / ink 暖黑主按钮 / ghost 描边 / quiet 轻灰 */
    variant?: 'primary' | 'ink' | 'ghost' | 'quiet' | 'danger'
    /** 高度档位：md 46px / sm 40px */
    size?: 'md' | 'sm'
    /** 是否铺满父容器宽度 */
    block?: boolean
    disabled?: boolean
    type?: 'button' | 'submit' | 'reset'
  }>(),
  {
    variant: 'primary',
    size: 'md',
    block: false,
    disabled: false,
    type: 'button',
  },
)
</script>

<template>
  <button
    :type="type"
    class="btn"
    :class="[`btn--${variant}`, `btn--${size}`, { 'btn--block': block }]"
    :disabled="disabled"
  >
    <slot />
  </button>
</template>

<style scoped>
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--sp-2);
  min-height: 46px;
  padding: 0 var(--sp-6);
  border: 1px solid transparent;
  border-radius: var(--r-md);
  font-size: var(--fs-sm);
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition:
    transform var(--dur) var(--ease),
    background var(--dur) var(--ease),
    border-color var(--dur) var(--ease),
    color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.btn:active:not(:disabled) {
  transform: translateY(1px);
}

.btn:disabled {
  opacity: 0.48;
  cursor: not-allowed;
  box-shadow: none;
}

.btn--primary {
  background: var(--primary);
  color: var(--on-primary);
  box-shadow: var(--shadow-brand);
}

.btn--primary:hover:not(:disabled) {
  background: var(--primary-hover);
}

.btn--ink {
  background: var(--ink);
  color: var(--on-ink);
  box-shadow: 0 8px 20px rgba(31, 27, 23, 0.16);
}

.btn--ink:hover:not(:disabled) {
  background: var(--ink-hover);
}

.btn--ghost {
  border-color: var(--line-strong);
  color: var(--text);
  background: rgba(255, 255, 255, 0.72);
}

.btn--ghost:hover:not(:disabled) {
  border-color: var(--primary-line);
  color: var(--primary);
  background: var(--primary-soft);
}

.btn--quiet {
  min-height: 42px;
  padding: 0 var(--sp-4);
  color: var(--muted);
  border-color: var(--line);
  background: var(--bg-soft);
}

.btn--quiet:hover:not(:disabled) {
  color: var(--text-strong);
  border-color: var(--line-strong);
}

.btn--danger {
  background: var(--danger);
  color: #fff;
}

.btn--danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--danger) 88%, #000);
}

.btn--sm {
  min-height: 40px;
  padding: 0 var(--sp-4);
}

.btn--block {
  width: 100%;
}
</style>
