<script setup lang="ts">
/**
 * PageHead —— 页面顶部标题区
 *
 * 对齐原型 base.css `.pagehead`：上方 mono 小标 + 衬线主标题 + 说明，右侧可挂操作按钮。
 */
import { useSlots } from 'vue'

withDefaults(
  defineProps<{
    eyebrow?: string
    title: string
    lede?: string
    /** 显式控制是否显示右侧动作区；传入 #side 插槽时也会自动显示 */
    side?: boolean
  }>(),
  {
    eyebrow: '',
    lede: '',
    side: false,
  },
)

const slots = useSlots()
</script>

<template>
  <header class="pagehead">
    <div class="pagehead__text">
      <p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p>
      <h1 class="h-xl">
        <slot name="title">
          {{ title }}<em v-if="slots.em" class="em-primary"><slot name="em" /></em>
        </slot>
      </h1>
      <p v-if="lede" class="lede">{{ lede }}</p>
    </div>

    <div v-if="side || slots.side" class="pagehead__side">
      <slot name="side" />
    </div>
  </header>
</template>

<style scoped>
.pagehead {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--sp-6);
  padding: var(--sp-12) 0 var(--sp-5);
  border-bottom: 1px solid var(--line);
}

.pagehead__text {
  flex: 1 1 440px;
  min-width: 0;
}

.pagehead h1 {
  font-size: clamp(32px, 3.4vw, 48px);
}

.pagehead .lede {
  margin-top: var(--sp-2);
}

.pagehead__side {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  padding-bottom: 4px;
}

@media (max-width: 640px) {
  .pagehead {
    padding-top: var(--sp-8);
  }
  .pagehead__side {
    width: 100%;
  }
}
</style>
