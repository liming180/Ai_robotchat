<script setup lang="ts">
/**
 * SectionHead —— 分区标题头
 *
 * 兼容原型里的两种节头：
 * - 带 desc（或仅标题+右侧动作）：对齐 `.section-head`，底部分隔线，右栏为说明或操作按钮
 * - 带 count：对齐 `.sect-head`，左侧 kicker + h2，右侧结果显示数量或链接
 */
import { useSlots } from 'vue'

withDefaults(
  defineProps<{
    title: string
    kicker?: string
    count?: string
    desc?: string
  }>(),
  {
    kicker: '',
    count: '',
    desc: '',
  },
)

const slots = useSlots()
</script>

<template>
  <!-- 列表分区头（如广场、个人空间）：kicker + 标题 + 右侧统计/链接 -->
  <div v-if="count" class="sect-head">
    <div class="sect-head__left">
      <span v-if="kicker" class="sect-head__kicker">{{ kicker }}</span>
      <h2>{{ title }}</h2>
    </div>
    <span class="sect-head__count">{{ count }}</span>
    <div v-if="slots.action" class="sect-head__action">
      <slot name="action" />
    </div>
  </div>

  <!-- 叙述分区头（如首页各带）：kicker + 大标题 + 右侧说明或动作 -->
  <div v-else class="section-head">
    <div>
      <p v-if="kicker" class="section-head__kicker">{{ kicker }}</p>
      <h2 class="h-lg">{{ title }}</h2>
    </div>
    <p v-if="desc" class="section-head__desc">{{ desc }}</p>
    <div v-else-if="slots.action" class="section-head__action">
      <slot name="action" />
    </div>
  </div>
</template>

<style scoped>
/* ---- 叙述分区头：带底线 ---- */
.section-head {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 26em);
  align-items: end;
  gap: var(--sp-8);
  padding-bottom: var(--sp-5);
  border-bottom: 1px solid var(--line);
}

.section-head__kicker {
  margin: 0 0 var(--sp-2);
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.16em;
  color: var(--muted-dim);
}

.section-head h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  color: var(--text-strong);
  line-height: var(--lh-tight);
}

.section-head__desc {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted-dim);
  text-align: right;
}

.section-head__action {
  display: flex;
  justify-content: flex-end;
}

/* ---- 列表分区头：无底线，偏紧凑 ---- */
.sect-head {
  display: flex;
  align-items: flex-end;
  gap: var(--sp-4);
  padding: var(--sp-10) 0 var(--sp-5);
}

.sect-head__left {
  min-width: 0;
}

.sect-head__kicker {
  display: block;
  margin-bottom: 6px;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.14em;
  color: var(--muted-dim);
}

.sect-head h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.2;
}

.sect-head__count {
  margin-left: auto;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
  white-space: nowrap;
}

.sect-head__action {
  display: inline-flex;
  align-items: center;
}

@media (max-width: 980px) {
  .section-head {
    grid-template-columns: 1fr;
    gap: var(--sp-3);
  }
  .section-head__desc {
    text-align: left;
  }
  .section-head__action {
    justify-content: flex-start;
  }
}
</style>
