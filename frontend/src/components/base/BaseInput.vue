<script setup lang="ts">
/**
 * BaseInput —— 输入与搜索框原语
 *
 * 统一原型 `.input`（表单单行输入）与 `.search`（带左右前缀后缀的搜索框）两种外观。
 */
import { ref, useSlots } from 'vue'

withDefaults(
  defineProps<{
    modelValue: string
    type?: 'text' | 'search' | 'email' | 'password'
    placeholder?: string
    ariaLabel?: string
    invalid?: boolean
    /** 外观尺寸：md 常规表单框（46px） / search 搜索栏框（48px） */
    size?: 'md' | 'search'
    disabled?: boolean
    required?: boolean
  }>(),
  {
    type: 'text',
    placeholder: '',
    ariaLabel: undefined,
    invalid: false,
    size: 'md',
    disabled: false,
    required: false,
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
}>()

const slots = useSlots()
const inputRef = ref<HTMLInputElement | null>(null)

const onInput = (event: Event) => {
  emit('update:modelValue', (event.target as HTMLInputElement).value)
}

defineExpose({
  focus: () => inputRef.value?.focus(),
  inputEl: inputRef,
})
</script>

<template>
  <label
    class="base-input"
    :class="[
      `base-input--${size}`,
      {
        'is-invalid': invalid,
        'has-prefix': Boolean(slots.prefix),
        'has-suffix': Boolean(slots.suffix),
      },
    ]"
  >
    <span v-if="slots.prefix" class="base-input__prefix" aria-hidden="true">
      <slot name="prefix" />
    </span>

    <input
      ref="inputRef"
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :aria-label="ariaLabel"
      :aria-invalid="invalid || undefined"
      :disabled="disabled"
      :required="required"
      @input="onInput"
    />

    <span v-if="slots.suffix" class="base-input__suffix">
      <slot name="suffix" />
    </span>
  </label>
</template>

<style scoped>
.base-input {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
}

.base-input input {
  width: 100%;
  min-height: 46px;
  padding: 0 var(--sp-4);
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  color: var(--text);
  font: inherit;
  font-size: var(--fs-sm);
  transition: border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}

.base-input--search input {
  min-height: 48px;
}

.base-input.has-prefix input {
  padding-left: 42px;
}

.base-input.has-suffix input {
  padding-right: 68px;
}

.base-input input::placeholder {
  color: var(--muted-dim);
}

.base-input input:focus {
  outline: none;
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.base-input.is-invalid input {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.base-input input:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.base-input__prefix {
  position: absolute;
  left: 14px;
  display: inline-flex;
  align-items: center;
  color: var(--muted-dim);
  pointer-events: none;
}

.base-input__suffix {
  position: absolute;
  right: 12px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
</style>
