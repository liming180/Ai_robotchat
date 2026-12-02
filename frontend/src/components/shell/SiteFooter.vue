<script setup lang="ts">
/**
 * SiteFooter —— 统一页脚
 *
 * 对齐原型 base.css `.footer`，包含朝暮品牌标识、常用跳转与私密说明。
 */
import BrandMark from '@/components/nova/BrandMark.vue'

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
  <footer class="footer" :class="`footer--${tone}`">
    <div class="shell footer__in">
      <router-link class="brand" to="/" aria-label="朝暮">
        <BrandMark size="sm" :tone="tone" />
      </router-link>

      <nav class="footer__links" aria-label="页脚导航">
        <router-link to="/square">伴侣广场</router-link>
        <router-link to="/create">创建伴侣</router-link>
        <router-link to="/history">聊天记录</router-link>
        <router-link to="/memory">记忆管理</router-link>
        <router-link to="/profile">我的空间</router-link>
      </nav>

      <p class="footer__note">{{ note }}</p>
    </div>
  </footer>
</template>

<style scoped>
.footer {
  border-top: 1px solid var(--line);
  margin-top: var(--sp-20);
  padding: var(--sp-8) 0 var(--sp-12);
}

.footer--dark {
  background: var(--ink);
  color: var(--on-ink);
  border-top-color: transparent;
}

.shell {
  width: 100%;
  max-width: var(--container);
  margin: 0 auto;
  padding: 0 var(--gutter);
}

.footer__in {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-6);
}

.brand {
  display: inline-flex;
  align-items: center;
}

.footer__links {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-5);
  margin-left: auto;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
}

.footer--dark .footer__links {
  color: rgba(250, 247, 242, 0.72);
}

.footer__links a {
  min-height: 40px;
  display: inline-flex;
  align-items: center;
}

.footer__links a:hover {
  color: var(--primary);
}

.footer--dark .footer__links a:hover {
  color: var(--brand);
}

.footer__note {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.footer--dark .footer__note {
  color: rgba(250, 247, 242, 0.56);
}

@media (max-width: 640px) {
  .footer {
    margin-top: var(--sp-12);
  }
  .footer__links {
    margin-left: 0;
    gap: var(--sp-4);
  }
}
</style>
