<template>
  <AppShell>
    <!-- ===== Hero ===== -->
    <section class="hero">
      <div class="hero__text">
        <p class="eyebrow">
          <Sparkles :size="13" aria-hidden="true" />
          Companion Square
        </p>
        <h1 class="h-xl">今天，想和谁聊聊？</h1>
        <p class="lede">
          每一位伙伴都有自己的性格与专长。点击封面可查看人设与更多设定，选一个懂你此刻心情的人开始对话。
        </p>
      </div>
      <div class="hero__cta">
        <BaseButton variant="ink" @click="router.push('/create')">
          <Plus :size="15" />
          创建专属伴侣
        </BaseButton>
      </div>
    </section>

    <p v-if="companionStore.error" class="form-error" role="alert">
      {{ companionStore.error }}
    </p>

    <!-- ===== 搜索 + 分类筛选 ===== -->
    <section class="finder" aria-label="搜索和筛选">
      <div class="search-wrap">
        <BaseInput
          ref="searchInput"
          v-model.trim="searchQuery"
          type="search"
          size="search"
          placeholder="搜索名字、性格或标签"
          aria-label="搜索伴侣"
        >
          <template #prefix>
            <Search :size="16" />
          </template>
          <template #suffix>
            <button
              v-if="searchQuery"
              type="button"
              class="search-clear"
              title="清空搜索"
              aria-label="清空搜索"
              @click="searchQuery = ''"
            >
              <X :size="13" />
            </button>
            <kbd class="search-kbd">{{ shortcutHint }}</kbd>
          </template>
        </BaseInput>
      </div>

      <div class="chips" role="group" aria-label="伴侣分类">
        <BaseChip
          v-for="cat in categories"
          :key="cat"
          :pressed="selectedCategory === cat"
          @click="selectedCategory = cat"
        >
          {{ cat }}
        </BaseChip>
      </div>
    </section>

    <!-- ===== 伙伴网格 ===== -->
    <SectionHead
      :kicker="resultKicker"
      :title="resultTitle"
      :count="`${filteredCompanions.length} 个结果`"
    />

    <!-- 首屏无数据时展示与真实卡片等高的骨架网格 -->
    <div v-if="showSkeleton" class="grid" aria-busy="true" aria-label="正在加载伙伴">
      <div v-for="i in 6" :key="i" class="co co--skeleton">
        <div class="co__cover co__cover--skeleton">
          <SkeletonBlock variant="text" :rows="1" width="108px" :height="108" class="skeleton-circle" />
        </div>
        <div class="co__body">
          <SkeletonBlock variant="text" :rows="2" :height="16" />
          <div class="co__foot">
            <SkeletonBlock variant="text" :rows="1" width="60%" :height="12" />
          </div>
        </div>
      </div>
    </div>

    <!-- 卡片网格 -->
    <div v-else-if="filteredCompanions.length" class="grid">
      <article
        v-for="(companion, index) in filteredCompanions"
        :key="companion.id"
        class="co"
      >
        <div
          class="co__cover"
          :style="coverStyle(index)"
          role="button"
          tabindex="0"
          :aria-label="`查看 ${companion.name} 的档案`"
          @click="openDetail(companion)"
          @keydown.enter="openDetail(companion)"
        >
          <span class="co__art">
            <img
              :src="avatarSrc(companion)"
              :alt="companion.name"
              @error="handleAvatarError"
            />
          </span>
          <span class="co__badge">{{ companion.category || '日常聊天' }}</span>

          <div class="co__acts">
            <div v-if="companionStore.canManage(companion, userStore.userId || '')" class="manage-wrap">
              <button
                type="button"
                class="co__icon"
                title="管理伴侣"
                aria-label="管理伴侣"
                @click.stop="toggleMenu(companion.id)"
              >
                <MoreHorizontal :size="16" />
              </button>
              <div v-if="openMenuId === companion.id" class="manage-menu" @click.stop>
                <button type="button" @click="editCompanion(companion.id)">编辑</button>
                <button type="button" class="danger" @click="openDeleteDialog(companion)">删除</button>
              </div>
            </div>

            <button
              type="button"
              class="co__fav"
              :aria-pressed="companion.isFavorite"
              :aria-label="`${companion.isFavorite ? '取消收藏' : '收藏'}${companion.name}`"
              :title="companion.isFavorite ? '取消收藏' : '收藏'"
              @click.stop="toggleFavorite(companion.id)"
            >
              <Heart :size="16" :fill="companion.isFavorite ? 'currentColor' : 'none'" />
            </button>
          </div>
        </div>

        <div class="co__body">
          <div class="co__who">
            <span class="co__name">{{ companion.name }}</span>
            <span v-if="companion.personality" class="co__trait">{{ companion.personality }}</span>
            <span v-if="!companion.isPreset" class="co__custom">专属</span>
          </div>
          <p class="co__desc">{{ companion.description || '随时都在的聊天伙伴。' }}</p>
          <ul v-if="companion.tags.length" class="co__tags">
            <li v-for="tag in companion.tags.slice(0, 3)" :key="tag">{{ tag }}</li>
          </ul>
          <div class="co__foot">
            <span>默契 <b>{{ companion.intimacy }}%</b></span>
            <div class="meter">
              <i :style="{ width: `${Math.max(companion.intimacy, 3)}%` }" />
            </div>
            <router-link class="co__go" :to="`/chat/${companion.id}`">
              开始聊天 <span aria-hidden="true">→</span>
            </router-link>
          </div>
        </div>
      </article>

      <router-link
        v-if="!searchQuery && selectedCategory === '全部'"
        to="/create"
        class="co co--new"
      >
        <span class="new-icon">
          <Plus :size="20" />
        </span>
        <strong>创建专属伴侣</strong>
        <span class="hint">名字、头像、性格、说话方式，打造只属于你的伙伴</span>
      </router-link>
    </div>

    <!-- 空态 -->
    <EmptyState
      v-else
      icon="search"
      :title="companionStore.allCompanions.length === 0 ? '还没有可用的伴侣' : '暂时没有找到合适的伙伴'"
      :description="companionStore.allCompanions.length === 0 ? '可以从创建一个专属伴侣开始，或者稍后再试。' : '换一个关键词，或者看看其他分类。'"
      class="square-empty"
    >
      <BaseButton
        v-if="companionStore.allCompanions.length === 0"
        variant="ink"
        size="sm"
        @click="router.push('/create')"
      >
        创建专属伴侣
      </BaseButton>
      <BaseButton v-else variant="ghost" size="sm" @click="resetFilters">
        查看全部伴侣
      </BaseButton>
    </EmptyState>

    <!-- ===== 伴侣详情弹窗（点击封面打开） ===== -->
    <ModalDialog
      v-model="detailOpen"
      :title="detailCompanion?.name || ''"
      :description="detailCompanion ? `${detailCompanion.personality || '专属伙伴'} · ${detailCompanion.category || '日常聊天'}` : ''"
      :width="500"
    >
      <template v-if="detailCompanion">
        <div class="detail-top">
          <AvatarImage
            :src="avatarSrc(detailCompanion)"
            :name="detailCompanion.name"
            :seed="detailCompanion.id"
            size="md"
          />
          <p class="detail-desc">{{ detailCompanion.description || '还没有伴侣简介。' }}</p>
        </div>

        <div class="detail-box">
          <p class="detail-kicker">角色设定与标签</p>
          <p v-if="detailCompanion.systemPrompt" class="detail-prompt">
            {{ detailCompanion.systemPrompt }}
          </p>
          <ul v-if="detailCompanion.tags.length" class="co__tags detail-tags">
            <li v-for="t in detailCompanion.tags" :key="t">{{ t }}</li>
          </ul>
          <div class="detail-kb">
            <span v-if="detailKnowledgeLoading">知识库：正在读取…</span>
            <span v-else-if="detailKnowledgeError">知识库：{{ detailKnowledgeError }}</span>
            <template v-else>知识库：{{ detailCollections.length }} 个 · {{ detailDocumentCount }} 篇文档 · {{ detailChunkCount }} 个切片</template>
            <BaseButton variant="quiet" size="sm" @click="goKnowledgeManagement">{{ detailCompanion.isPreset ? '查看知识库' : '管理知识库' }}</BaseButton>
          </div>
        </div>
      </template>

      <template #footer>
        <template v-if="detailCompanion">
          <BaseButton variant="ghost" size="sm" @click="toggleFavorite(detailCompanion.id)">
            {{ detailCompanion.isFavorite ? '取消收藏' : '收藏伴侣' }}
          </BaseButton>
          <BaseButton variant="ink" size="sm" @click="goChatFromDetail">
            开始聊天 →
          </BaseButton>
        </template>
      </template>
    </ModalDialog>

    <!-- ===== 删除伴侣确认弹窗 ===== -->
    <ModalDialog
      v-model="deleteOpen"
      :title="deleteTarget ? `删除伴侣「${deleteTarget.name}」？` : ''"
      description="此操作不可恢复，将永久清理与该伴侣相关的聊天记录、收藏与默契值。"
      :width="480"
      :close-on-backdrop="!deleting"
      :close-on-esc="!deleting"
      @close="resetDeleteState"
    >
      <template v-if="deleteTarget">
        <p class="delete-note">你的个人记忆与心情记录不受影响。</p>
        <label class="field">
          <span>请输入伴侣名称 <strong>{{ deleteTarget.name }}</strong> 以确认</span>
          <BaseInput
            v-model="deleteConfirmName"
            placeholder="在此输入伴侣名称"
            aria-label="输入伴侣名称确认删除"
            @keydown.enter="confirmDelete"
          />
        </label>
        <p v-if="deleteError" class="form-error delete-err" role="alert">{{ deleteError }}</p>
      </template>

      <template #footer>
        <BaseButton variant="quiet" size="sm" :disabled="deleting" @click="deleteOpen = false">
          取消
        </BaseButton>
        <BaseButton
          variant="primary"
          size="sm"
          :disabled="!deleteTarget || deleteConfirmName !== deleteTarget.name || deleting"
          @click="confirmDelete"
        >
          {{ deleting ? '删除中…' : '确认删除' }}
        </BaseButton>
      </template>
    </ModalDialog>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Heart, MoreHorizontal, Plus, Search, Sparkles, X } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseChip from '@/components/base/BaseChip.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import SectionHead from '@/components/base/SectionHead.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import { useCompanionStore } from '@/stores/companion'
import { useUserStore } from '@/stores/user'
import { javaFetch } from '@/lib/api'
import type { KnowledgeCollection } from '@/stores/knowledge'
import { useToast } from '@/composables/useToast'
import { resolveCompanionAvatar } from '@/lib/companionAvatar'
import type { Companion } from '@/types'

const router = useRouter()
const companionStore = useCompanionStore()
const userStore = useUserStore()
const toast = useToast()

const shortcutHint =
  typeof navigator !== 'undefined' && /mac/i.test(navigator.platform) ? '⌘K' : 'Ctrl K'

const searchInput = ref<InstanceType<typeof BaseInput> | null>(null)
const searchQuery = ref('')
const selectedCategory = ref('全部')
const openMenuId = ref('')

const categories = computed(() => {
  const base = companionStore.categories.filter(c => c !== '全部')
  return ['全部', ...base, '已收藏']
})

const showSkeleton = computed(
  () => companionStore.loading && companionStore.allCompanions.length === 0,
)

const filteredCompanions = computed(() => {
  let list = companionStore.allCompanions
  if (selectedCategory.value === '已收藏') {
    list = list.filter(c => c.isFavorite)
  } else if (selectedCategory.value !== '全部') {
    list = list.filter(c => c.category === selectedCategory.value)
  }

  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return list
  return list.filter(
    c =>
      c.name.toLowerCase().includes(q) ||
      c.description.toLowerCase().includes(q) ||
      c.personality.toLowerCase().includes(q) ||
      c.category.toLowerCase().includes(q) ||
      c.tags.some(t => t.toLowerCase().includes(q)),
  )
})

const resultKicker = computed(() => (searchQuery.value ? '搜索结果' : '认识新朋友'))
const resultTitle = computed(() =>
  selectedCategory.value === '全部' ? '发现更多伙伴' : selectedCategory.value,
)

const coverPalette = [
  ['#e8b39c', '#c07a63'],
  ['#9fb6cd', '#5f768f'],
  ['#e9c88e', '#bd9555'],
  ['#a9a6d6', '#6663a0'],
  ['#8e9fb0', '#4b5b6b'],
]

const coverStyle = (index: number) => {
  const [c1, c2] = coverPalette[index % coverPalette.length]
  return { '--c1': c1, '--c2': c2 }
}

const avatarSrc = (companion: Companion) => resolveCompanionAvatar(companion.avatar)

const handleAvatarError = (event: Event) => {
  const img = event.target as HTMLImageElement | null
  if (img) img.src = resolveCompanionAvatar(undefined)
}

const resetFilters = () => {
  searchQuery.value = ''
  selectedCategory.value = '全部'
}

const toggleFavorite = async (id: string) => {
  try {
    await companionStore.toggleFavorite(id)
    const target = companionStore.getCompanionById(id)
    if (target) {
      toast.success(target.isFavorite ? `已收藏 ${target.name}` : `已取消收藏 ${target.name}`)
    }
  } catch (e) {
    companionStore.error = `收藏操作失败：${(e as Error).message}`
  }
}

/* ---------- 详情弹窗 ---------- */
const detailOpen = ref(false)
const detailCompanionId = ref('')
const detailCompanion = computed(() =>
  detailCompanionId.value ? companionStore.getCompanionById(detailCompanionId.value) : undefined,
)

const detailCollections = ref<KnowledgeCollection[]>([])
const detailKnowledgeLoading = ref(false)
const detailKnowledgeError = ref('')
const detailDocumentCount = computed(() => detailCollections.value.reduce((sum, item) => sum + item.documentCount, 0))
const detailChunkCount = computed(() => detailCollections.value.reduce((sum, item) => sum + item.chunkCount, 0))
const openDetail = async (companion: Companion) => {
  detailCompanionId.value = companion.id
  detailOpen.value = true
  detailCollections.value = []
  detailKnowledgeError.value = ''
  detailKnowledgeLoading.value = true
  try {
    const data = await javaFetch<{ items?: KnowledgeCollection[] }>(`/api/v1/knowledge/collections?companionId=${encodeURIComponent(companion.id)}`)
    detailCollections.value = data?.items ?? []
  } catch (e) { detailKnowledgeError.value = (e as Error).message || '暂时无法加载' }
  finally { detailKnowledgeLoading.value = false }
}
const goKnowledgeManagement = () => {
  if (!detailCompanion.value) return
  detailOpen.value = false
  if (detailCompanion.value.isPreset) router.push({ path: `/chat/${detailCompanion.value.id}`, query: { knowledge: '1' } })
  else router.push({ path: '/create', query: { edit: detailCompanion.value.id } })
}

const goChatFromDetail = () => {
  if (!detailCompanion.value) return
  const id = detailCompanion.value.id
  detailOpen.value = false
  router.push(`/chat/${id}`)
}

/* ---------- 管理菜单与删除弹窗 ---------- */
const toggleMenu = (id: string) => {
  openMenuId.value = openMenuId.value === id ? '' : id
}

const editCompanion = (id: string) => {
  openMenuId.value = ''
  router.push({ path: '/create', query: { edit: id } })
}

const deleteOpen = ref(false)
const deleteTarget = ref<Companion | null>(null)
const deleteConfirmName = ref('')
const deleteError = ref('')
const deleting = ref(false)

const openDeleteDialog = (companion: Companion) => {
  openMenuId.value = ''
  deleteTarget.value = companion
  deleteConfirmName.value = ''
  deleteError.value = ''
  deleteOpen.value = true
}

const resetDeleteState = () => {
  if (deleting.value) return
  deleteTarget.value = null
  deleteConfirmName.value = ''
  deleteError.value = ''
}

const confirmDelete = async () => {
  if (!deleteTarget.value || deleting.value) return
  if (deleteConfirmName.value !== deleteTarget.value.name) return
  deleting.value = true
  deleteError.value = ''
  try {
    await companionStore.deleteCompanion(deleteTarget.value.id)
    toast.success(`已删除「${deleteTarget.value.name}」`)
    deleteOpen.value = false
    resetDeleteState()
  } catch (e) {
    deleteError.value = `删除失败：${(e as Error).message}`
  } finally {
    deleting.value = false
  }
}

const closeMenuOnOutside = () => {
  openMenuId.value = ''
}

const onKeydown = (e: KeyboardEvent) => {
  if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'k') return
  const active = document.activeElement as HTMLElement | null
  const inOtherInput =
    Boolean(active) &&
    active !== searchInput.value?.inputEl &&
    (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA' || active.isContentEditable)
  e.preventDefault()
  if (!inOtherInput) searchInput.value?.focus()
}

onMounted(() => {
  companionStore.loadCompanions()
  document.addEventListener('click', closeMenuOnOutside)
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  document.removeEventListener('click', closeMenuOnOutside)
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
/* ---------- Hero ---------- */

.hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--sp-6);
  padding: var(--sp-16) 0 var(--sp-8);
}

.hero__text {
  min-width: 0;
  flex: 1 1 520px;
}

.hero .eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.hero h1 {
  font-size: clamp(36px, 4.6vw, 58px);
}

.hero .lede {
  margin-top: var(--sp-4);
  max-width: 42em;
}

.hero__cta {
  display: flex;
  gap: var(--sp-3);
  padding-bottom: 6px;
}

/* ---------- 搜索与筛选 ---------- */

.finder {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  padding-bottom: var(--sp-6);
  border-bottom: 1px solid var(--line);
}

.search-wrap {
  flex: 1 1 320px;
  max-width: 460px;
}

.search-clear {
  display: grid;
  width: 24px;
  height: 24px;
  place-items: center;
  border-radius: 50%;
  background: var(--bg-sunk);
  color: var(--muted);
}

.search-clear:hover {
  color: var(--text-strong);
}

.search-kbd {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  padding: 3px 7px;
  border: 1px solid var(--line);
  border-radius: 5px;
  background: var(--bg-hover);
  white-space: nowrap;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-left: auto;
}

/* ---------- 卡片网格（1280 三列 / 980 二列 / 640 单列） ---------- */

.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--sp-5);
}

.co {
  position: relative;
  display: flex;
  flex-direction: column;
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  box-shadow: var(--shadow-1);
  transition:
    transform var(--dur) var(--ease),
    border-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.co:hover {
  transform: translateY(-3px);
  border-color: var(--primary-line);
  box-shadow: var(--shadow-2);
}

.co--skeleton:hover {
  transform: none;
  border-color: var(--line);
  box-shadow: var(--shadow-1);
}

.co__cover {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 184px;
  border-radius: var(--r-md) var(--r-md) 0 0;
  overflow: hidden;
  cursor: pointer;
  background:
    radial-gradient(120% 90% at 50% -10%, var(--c1), transparent 62%),
    linear-gradient(158deg, var(--c1), var(--c2));
}

.co__cover--skeleton {
  background: var(--bg-hover);
  cursor: default;
}

.co__cover--skeleton::before,
.co__cover--skeleton::after {
  display: none;
}

.skeleton-circle :deep(.skeleton__bar) {
  border-radius: 50%;
}

.co__cover::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(255, 255, 255, 0.22) 0.6px, transparent 0.6px);
  background-size: 7px 7px;
  opacity: 0.5;
  mix-blend-mode: soft-light;
}

.co__cover::after {
  content: '';
  position: absolute;
  inset: auto 0 0 0;
  height: 60px;
  background: linear-gradient(to top, rgba(24, 20, 16, 0.3), transparent);
}

.co__art {
  position: relative;
  z-index: 1;
  width: 108px;
  height: 108px;
  border-radius: 50%;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.9);
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.55),
    0 0 0 10px rgba(255, 255, 255, 0.12),
    0 14px 28px rgba(24, 20, 16, 0.22);
  transition: transform var(--dur) var(--ease);
}

.co:hover .co__art {
  transform: translateY(-2px) scale(1.03);
}

.co__art img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.co__badge {
  position: absolute;
  top: 12px;
  left: 12px;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  font-size: var(--fs-xs);
  color: var(--text-strong);
  background: rgba(250, 247, 242, 0.93);
  border-radius: var(--r-pill);
}

.co__acts {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 3;
  display: flex;
  gap: 6px;
}

.co__fav,
.co__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: rgba(250, 247, 242, 0.88);
  color: var(--muted);
  transition: color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.co__fav:hover,
.co__fav[aria-pressed='true'],
.co__icon:hover {
  color: var(--primary);
  background: #ffffff;
}

.manage-wrap {
  position: relative;
}

.manage-menu {
  position: absolute;
  top: 42px;
  right: 0;
  z-index: 5;
  display: flex;
  min-width: 108px;
  flex-direction: column;
  padding: 4px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  box-shadow: var(--shadow-2);
}

.manage-menu button {
  padding: 8px 10px;
  border-radius: var(--r-sm);
  font-size: var(--fs-sm);
  color: var(--text);
  text-align: left;
}

.manage-menu button:hover {
  background: var(--bg-hover);
}

.manage-menu .danger {
  color: var(--primary);
}

/* ---------- 卡片内容 ---------- */

.co__body {
  padding: var(--sp-5);
  display: flex;
  flex-direction: column;
  flex: 1;
}

.co__who {
  display: flex;
  align-items: baseline;
  gap: var(--sp-3);
}

.co__name {
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.3;
}

.co__trait {
  font-size: var(--fs-xs);
  color: var(--primary);
}

.co__custom {
  margin-left: auto;
  font-size: var(--fs-xs);
  padding: 1px 7px;
  border-radius: var(--r-pill);
  background: var(--accent-soft);
  color: var(--accent);
}

.co__desc {
  margin: var(--sp-3) 0 0;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted);
  min-height: 2.9em;
}

.co__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: var(--sp-4);
}

.co__tags li {
  padding: 3px 10px;
  font-size: var(--fs-xs);
  color: var(--muted);
  background: var(--bg-hover);
  border-radius: var(--r-sm);
}

.co__foot {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-top: auto;
  padding-top: var(--sp-4);
  border-top: 1px solid var(--line-soft);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.co__foot .meter {
  flex: 1 1 auto;
}

.co__foot b {
  font-weight: 600;
  color: var(--primary);
}

.co__go {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  min-height: 36px;
  font-size: var(--fs-sm);
  color: var(--text);
  white-space: nowrap;
}

.co:hover .co__go {
  color: var(--primary);
}

/* ---------- 新建占位卡 ---------- */

.co--new {
  align-items: center;
  justify-content: center;
  gap: var(--sp-3);
  min-height: 320px;
  padding: var(--sp-8);
  border-style: dashed;
  border-color: var(--line-strong);
  background: transparent;
  box-shadow: none;
  text-align: center;
}

.co--new:hover {
  transform: none;
  border-color: var(--primary-line);
  background: var(--primary-soft);
}

.co--new .new-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
  color: var(--muted);
}

.co--new strong {
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.co--new .hint {
  font-size: var(--fs-sm);
  color: var(--muted-dim);
  max-width: 16em;
}

.square-empty {
  margin-top: var(--sp-6);
}

/* ---------- 弹窗细节 ---------- */

.detail-top {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3);
  margin-bottom: var(--sp-4);
}

.detail-desc {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted);
}

.detail-box {
  padding: var(--sp-4);
  background: var(--bg);
  border: 1px solid var(--line-soft);
  border-radius: var(--r-md);
}

.detail-kicker {
  margin: 0 0 8px;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.detail-prompt {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--text);
}

.detail-tags {
  margin-top: var(--sp-3);
}

.detail-kb {
  margin-top: var(--sp-3);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.delete-note {
  margin: 0 0 var(--sp-3);
  padding: var(--sp-3);
  border-radius: var(--r-sm);
  background: var(--bg-sunk);
  font-size: var(--fs-xs);
  color: var(--muted);
}

.delete-err {
  margin-top: var(--sp-3);
  margin-bottom: 0;
}

/* ---------- 响应式（统一 980 / 640） ---------- */

@media (max-width: 980px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .chips {
    margin-left: 0;
  }
}

@media (max-width: 640px) {
  .hero {
    padding-top: var(--sp-10);
  }
  .hero__cta {
    width: 100%;
  }
  .hero__cta :deep(.btn) {
    flex: 1;
  }
  .search-wrap {
    max-width: none;
  }
  .grid {
    grid-template-columns: 1fr;
  }
  .co__cover {
    height: 168px;
  }
}
</style>
