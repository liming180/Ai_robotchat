<script setup lang="ts">
/**
 * TopBar —— 统一顶栏
 *
 * 对齐原型 base.css `.topbar` + 断点 980px / 640px。
 * 品牌使用 <BrandMark size="md" />（33px 徽章 + 20px 衬线「朝暮」，无副标题）。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { LogOut, Menu, X } from 'lucide-vue-next'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import BrandMark from '@/components/nova/BrandMark.vue'
import { useUserStore } from '@/stores/user'
import { useCompanionStore } from '@/stores/companion'

withDefaults(
  defineProps<{
    /** 是否吸顶，默认 true */
    sticky?: boolean
    /** 极简模式（隐藏中间主导航，用于特殊聚焦场景） */
    minimal?: boolean
  }>(),
  {
    sticky: true,
    minimal: false,
  },
)

const userStore = useUserStore()
const companionStore = useCompanionStore()
const router = useRouter()
const route = useRoute()

const mobileOpen = ref(false)

/** 对话室默认跳转首位伴侣，没有加载列表时兜底 preset-1 */
const chatEntryPath = computed(() => {
  const firstId = companionStore.allCompanions[0]?.id || 'preset-1'
  return `/chat/${firstId}`
})

const navItems = computed(() => [
  { label: '首页', to: '/', name: 'home' },
  { label: '伴侣广场', to: '/square', name: 'square' },
  { label: '对话室', to: chatEntryPath.value, name: 'chat' },
  { label: '聊天记录', to: '/history', name: 'history' },
  { label: '记忆', to: '/memory', name: 'memory' },
  { label: '情绪', to: '/calendar', name: 'calendar' },
  { label: '随笔', to: '/notes', name: 'notes' },
])

const drawerExtras = [
  { label: '创建专属伴侣', to: '/create', name: 'create' },
  { label: '我的空间', to: '/profile', name: 'profile' },
]

const currentName = computed(() => String(route.name ?? ''))
const isActive = (name: string) => currentName.value === name

const handleLogout = () => {
  userStore.logout()
  mobileOpen.value = false
  router.push('/login')
}

const closeMobile = () => {
  mobileOpen.value = false
}

const syncResize = () => {
  if (window.innerWidth > 980) mobileOpen.value = false
}

onMounted(() => {
  document.addEventListener('click', closeMobile)
  window.addEventListener('resize', syncResize, { passive: true })
})

onUnmounted(() => {
  document.removeEventListener('click', closeMobile)
  window.removeEventListener('resize', syncResize)
})
</script>

<template>
  <header class="topbar" :class="{ 'topbar--sticky': sticky }">
    <div class="shell topbar__in">
      <router-link class="brand" to="/" aria-label="朝暮">
        <BrandMark size="md" />
      </router-link>

      <nav v-if="!minimal" class="nav" aria-label="主导航">
        <router-link
          v-for="item in navItems"
          :key="item.name"
          :to="item.to"
          :aria-current="isActive(item.name) ? 'page' : undefined"
        >
          {{ item.label }}
        </router-link>
      </nav>

      <div class="topbar__right">
        <router-link
          class="pill-link hide-xs"
          to="/profile"
          :aria-current="isActive('profile') ? 'page' : undefined"
        >
          我的空间
        </router-link>

        <router-link
          v-if="userStore.isAuthenticated"
          class="avatar-link"
          to="/profile"
          :title="userStore.user?.name || '我的空间'"
          aria-label="我的空间"
        >
          <AvatarImage
            :src="userStore.user?.avatar"
            :name="userStore.user?.name"
            :seed="userStore.user?.id || 'self'"
            size="sm"
          />
        </router-link>
        <router-link v-else class="pill-link" to="/login">登录</router-link>

        <button
          v-if="!minimal"
          class="nav-toggle"
          type="button"
          :aria-expanded="mobileOpen"
          aria-label="打开菜单"
          @click.stop="mobileOpen = !mobileOpen"
        >
          <Menu v-if="!mobileOpen" :size="18" />
          <X v-else :size="18" />
        </button>
      </div>
    </div>

    <div v-if="!minimal" class="mobile-drawer" :class="{ 'is-open': mobileOpen }" @click.stop>
      <router-link
        v-for="item in navItems"
        :key="item.name"
        :to="item.to"
        :aria-current="isActive(item.name) ? 'page' : undefined"
        @click="mobileOpen = false"
      >
        <span>{{ item.label }}</span>
        <span aria-hidden="true">→</span>
      </router-link>
      <router-link
        v-for="item in drawerExtras"
        :key="item.name"
        :to="item.to"
        :aria-current="isActive(item.name) ? 'page' : undefined"
        @click="mobileOpen = false"
      >
        <span>{{ item.label }}</span>
        <span aria-hidden="true">→</span>
      </router-link>
      <button
        v-if="userStore.isAuthenticated"
        type="button"
        class="mobile-drawer__out"
        @click="handleLogout"
      >
        <LogOut :size="16" />
        退出登录
      </button>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  z-index: 40;
  height: var(--topbar-h);
  background: rgba(250, 247, 242, 0.9);
  backdrop-filter: saturate(1.4) blur(14px);
  -webkit-backdrop-filter: saturate(1.4) blur(14px);
  border-bottom: 1px solid var(--line-soft);
}

.topbar--sticky {
  position: sticky;
  top: 0;
}

.shell {
  width: 100%;
  max-width: var(--container);
  margin: 0 auto;
  padding: 0 var(--gutter);
}

.topbar__in {
  display: flex;
  align-items: center;
  gap: var(--sp-6);
  height: 100%;
}

.brand {
  display: inline-flex;
  align-items: center;
  padding: 8px 4px;
  color: var(--text-strong);
  white-space: nowrap;
}

.nav {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
  margin-left: auto;
}

.nav a {
  display: inline-flex;
  align-items: center;
  min-height: 40px;
  padding: 0 var(--sp-3);
  border-radius: var(--r-md);
  font-size: var(--fs-sm);
  color: var(--muted);
  white-space: nowrap;
  transition: color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.nav a:hover {
  color: var(--text-strong);
  background: var(--bg-hover);
}

.nav a[aria-current='page'] {
  color: var(--text-strong);
  background: var(--bg-sunk);
  font-weight: 500;
}

.topbar__right {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-left: var(--sp-2);
}

.pill-link {
  display: inline-flex;
  align-items: center;
  min-height: 40px;
  padding: 0 var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-pill);
  font-size: var(--fs-sm);
  color: var(--muted);
  background: rgba(255, 255, 255, 0.7);
  white-space: nowrap;
  transition: border-color var(--dur) var(--ease), color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.pill-link:hover,
.pill-link[aria-current='page'] {
  border-color: var(--primary-line);
  color: var(--primary);
  background: var(--bg-soft);
}

.avatar-link {
  display: inline-flex;
  border-radius: 50%;
}

.nav-toggle {
  display: none;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  color: var(--text);
  background: var(--bg-soft);
  cursor: pointer;
}

.mobile-drawer {
  display: none;
  position: fixed;
  inset: var(--topbar-h) 0 0 0;
  z-index: 39;
  background: rgba(250, 247, 242, 0.98);
  backdrop-filter: blur(14px);
  padding: var(--sp-5) var(--gutter);
  border-top: 1px solid var(--line);
  flex-direction: column;
  gap: var(--sp-2);
  overflow-y: auto;
}

.mobile-drawer.is-open {
  display: flex;
}

.mobile-drawer a {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 48px;
  padding: 0 var(--sp-4);
  border-radius: var(--r-md);
  font-size: var(--fs-md);
  color: var(--text);
  border: 1px solid transparent;
}

.mobile-drawer a[aria-current='page'] {
  background: var(--bg-soft);
  border-color: var(--line);
  color: var(--primary);
  font-weight: 600;
}

.mobile-drawer__out {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-height: 48px;
  padding: 0 var(--sp-4);
  margin-top: var(--sp-2);
  border: 0;
  border-top: 1px solid var(--line-soft);
  background: transparent;
  font-size: var(--fs-sm);
  color: var(--muted);
  cursor: pointer;
}

@media (max-width: 980px) {
  .nav {
    display: none;
  }
  .nav-toggle {
    display: inline-flex;
  }
  .topbar__right {
    margin-left: auto;
  }
}

@media (max-width: 640px) {
  .pill-link.hide-xs {
    display: none;
  }
}
</style>
