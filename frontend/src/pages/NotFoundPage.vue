<template>
  <main class="notfound">
    <div class="notfound__in">
      <p class="notfound__num" aria-hidden="true">4<span>0</span>4</p>
      <h1>这一页没有留下痕迹</h1>
      <p>链接可能已经失效，或者它属于别人。回到首页，或者去伴侣广场找个伙伴聊聊。</p>

      <div class="notfound__actions">
        <BaseButton variant="ink" @click="router.push('/')">
          <ChevronLeft :size="14" />
          回到首页
        </BaseButton>
        <BaseButton variant="ghost" @click="router.push('/square')">去伴侣广场</BaseButton>
      </div>

      <nav class="notfound__links" aria-label="快捷入口">
        <router-link to="/square">伴侣广场</router-link>
        <router-link to="/memory">记忆</router-link>
        <router-link to="/notes">随笔</router-link>
        <router-link to="/profile">我的空间</router-link>
      </nav>

      <p class="notfound__code">ERROR 404 · PAGE NOT FOUND</p>
    </div>
  </main>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { ChevronLeft } from 'lucide-vue-next'
import BaseButton from '@/components/base/BaseButton.vue'

const router = useRouter()
</script>

<style scoped>
.notfound {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100dvh;
  padding: var(--sp-10) var(--sp-5);
  overflow: hidden;
  background: var(--bg);
}

.notfound::before {
  content: '';
  position: absolute;
  inset: -30% -10% auto 30%;
  height: 640px;
  background: radial-gradient(circle at 50% 40%, rgba(255, 139, 114, 0.22), transparent 64%);
  pointer-events: none;
}

.notfound__in {
  position: relative;
  z-index: 1;
  max-width: 30em;
  text-align: center;
}

.notfound__num {
  margin: 0;
  font-family: var(--serif);
  font-size: 132px;
  font-weight: 600;
  line-height: 0.92;
  letter-spacing: -0.04em;
  color: transparent;
  -webkit-text-stroke: 2px var(--muted-dim);
  user-select: none;
}

.notfound__num span {
  color: var(--primary);
  -webkit-text-stroke: 0;
}

.notfound h1 {
  margin: var(--sp-6) 0 0;
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.24;
}

.notfound p {
  margin: var(--sp-3) 0 0;
  font-size: var(--fs-md);
  line-height: 1.8;
  color: var(--muted);
}

.notfound__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--sp-3);
  margin-top: var(--sp-8);
}

.notfound__links {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--sp-6);
  margin: var(--sp-8) 0 0;
  padding-top: var(--sp-6);
  border-top: 1px solid var(--line-soft);
  font-size: var(--fs-sm);
  color: var(--muted-dim);
}

.notfound__links a {
  display: inline-flex;
  align-items: center;
  min-height: 40px;
}

.notfound__links a:hover {
  color: var(--primary);
}

.notfound__code {
  margin: var(--sp-6) 0 0;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.12em;
  color: var(--muted-dim);
}

@media (max-width: 980px) {
  .notfound__num {
    font-size: 72px;
  }
}
</style>
