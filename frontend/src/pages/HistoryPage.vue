<template>
  <AppShell footer-note="对话仅你可见">
    <main class="shell">
      <PageHead eyebrow="History" title="聊天记录" lede="按日期排，也可以按伴侣或关键词筛。">
        <template #side>
          <BaseButton variant="ghost" size="sm" @click="exportAll">导出全部</BaseButton>
          <BaseButton variant="ink" size="sm" @click="router.push('/square')">开始新对话</BaseButton>
        </template>
      </PageHead>

      <div v-if="chatStore.error" class="form-error" role="alert">
        <AlertCircle :size="14" />
        <span>{{ chatStore.error }}</span>
      </div>

      <!-- ===== 工具条 ===== -->
      <div class="toolbar">
        <BaseInput v-model="searchQuery" type="search" size="search" placeholder="搜索消息内容或伴侣名字" aria-label="搜索聊天记录" class="toolbar__search" />

        <div class="chips">
          <button type="button" class="chip" :aria-pressed="selectedCompanion === 'all'" @click="selectedCompanion = 'all'">全部</button>
          <button
            v-for="c in companionsWithChats"
            :key="c.id"
            type="button"
            class="chip"
            :aria-pressed="selectedCompanion === c.id"
            @click="selectedCompanion = c.id"
          >
            {{ c.name }}
          </button>
        </div>

        <select v-model="selectedTime" class="sort" aria-label="时间范围">
          <option v-for="o in timeOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
        </select>
      </div>

      <!-- ===== 分组列表 ===== -->
      <div v-if="loading && chatStore.conversations.length === 0" class="groups" aria-busy="true">
        <div v-for="n in 5" :key="n" class="conv">
          <SkeletonBlock variant="card" :count="1" />
          <div class="conv__main">
            <SkeletonBlock width="120px" :height="16" />
            <SkeletonBlock width="70%" :height="12" />
          </div>
        </div>
      </div>

      <EmptyState
        v-else-if="groupedConversations.length === 0"
        :icon="hasFilter ? 'search' : 'message'"
        :title="emptyTitle"
        :description="emptyDescription"
      >
        <BaseButton v-if="hasFilter" variant="quiet" size="sm" @click="resetFilters">清除筛选</BaseButton>
        <BaseButton v-else variant="primary" size="sm" @click="router.push('/square')">去挑个伴侣</BaseButton>
      </EmptyState>

      <div v-else class="groups">
        <section v-for="g in groupedConversations" :key="g.label" class="group">
          <div class="group__head">
            <span class="group__label">{{ g.label }}</span>
            <span class="group__count">{{ g.items.length }} 段</span>
            <time v-if="g.hint">{{ g.hint }}</time>
          </div>

          <div
            v-for="conv in g.items"
            :key="conv.id"
            class="conv"
            role="button"
            tabindex="0"
            @click="openConversation(conv)"
            @keydown.enter="openConversation(conv)"
          >
            <span class="conv__art"><AvatarImage :src="getCompanionAvatar(conv.companionId)" :name="getCompanionName(conv.companionId)" :seed="conv.companionId" size="sm" /></span>
            <div class="conv__main">
              <div class="conv__top">
                <span class="conv__name">{{ conv.title || '新对话' }}</span>
                <span class="conv__trait">{{ getCompanionName(conv.companionId) }} · {{ getCompanionTrait(conv.companionId) }}</span>
                <span class="conv__count">{{ conv.messages.length }} 条</span>
              </div>
              <p class="conv__last">{{ lastLineOf(conv) }}</p>
            </div>
            <div class="conv__side">
              <time class="conv__time">{{ formatTime(conv.updatedAt) }}</time>
              <button type="button" class="opbtn opbtn--warn" aria-label="删除这段对话" @click.stop="askDelete(conv)">
                <Trash2 :size="14" />
              </button>
              <span class="conv__go" aria-hidden="true"><ArrowRight :size="15" /></span>
            </div>
          </div>
        </section>

        <div class="tail">
          <span>{{ tailText }}</span>
          <button v-if="chatStore.conversations.length" type="button" class="linkbtn linkbtn--warn" @click="showClearConfirm = true">清空全部记录</button>
        </div>
      </div>
    </main>

    <!-- ===== 删除单段 ===== -->
    <ModalDialog
      :model-value="deleteTarget !== null"
      :title="deleteTarget ? `删除「${deleteTarget.title.slice(0, 20)}」？` : '删除这段对话？'"
      :description="deleteTarget ? `最后一句：${lastLineOf(deleteTarget)}` : ''"
      :width="440"
      :close-on-backdrop="!deleting"
      :close-on-esc="!deleting"
      @close="deleteTarget = null"
    >
      <p class="dialog-note">删掉之后无法恢复，这段对话里的内容也不会再出现在记忆提取里。</p>
      <p v-if="deleteError" class="form-error" role="alert">{{ deleteError }}</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="deleting" @click="deleteTarget = null">取消</BaseButton>
        <BaseButton variant="danger" :disabled="deleting" @click="confirmDelete">{{ deleting ? '删除中…' : '删除' }}</BaseButton>
      </template>
    </ModalDialog>

    <!-- ===== 清空全部 ===== -->
    <ModalDialog
      v-model="showClearConfirm"
      title="清空全部聊天记录？"
      :description="`共 ${chatStore.conversations.length} 段对话将被逐条删除。`"
      :width="440"
      :close-on-backdrop="!clearing"
      :close-on-esc="!clearing"
    >
      <p class="dialog-note">删掉之后无法恢复。已经归档到记忆和随笔里的内容不受影响。</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="clearing" @click="showClearConfirm = false">取消</BaseButton>
        <BaseButton variant="danger" :disabled="clearing" @click="clearAllHistory">{{ clearing ? '清空中…' : '全部删除' }}</BaseButton>
      </template>
    </ModalDialog>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { AlertCircle, ArrowRight, Trash2 } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import PageHead from '@/components/shell/PageHead.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import { useToast } from '@/composables/useToast'
import { resolveCompanionAvatar } from '@/lib/companionAvatar'
import { useChatStore } from '@/stores/chat'
import { useCompanionStore } from '@/stores/companion'

type Conv = ReturnType<typeof useChatStore>['conversations'][number]

const router = useRouter()
const chatStore = useChatStore()
const companionStore = useCompanionStore()
const toast = useToast()

const searchQuery = ref('')
const selectedTime = ref('all')
const selectedCompanion = ref('all')
const showClearConfirm = ref(false)
const clearing = ref(false)
const loading = ref(true)

const timeOptions = [
  { label: '全部时间', value: 'all' },
  { label: '今天', value: 'today' },
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' },
]

onMounted(async () => {
  loading.value = true
  try {
    await Promise.all([companionStore.loadCompanions().catch(() => {}), chatStore.loadConversations(undefined, true).catch(() => {})])
  } finally {
    loading.value = false
  }
})

/* ---------- 筛选 ---------- */
const companionsWithChats = computed(() => {
  const ids = new Set(chatStore.conversations.map(c => c.companionId))
  return companionStore.allCompanions.filter(c => ids.has(c.id))
})

const hasFilter = computed(() => Boolean(searchQuery.value) || selectedTime.value !== 'all' || selectedCompanion.value !== 'all')

const filteredConversations = computed(() => {
  let list = [...chatStore.conversations].sort((a, b) => +new Date(b.updatedAt) - +new Date(a.updatedAt))
  if (selectedCompanion.value !== 'all') list = list.filter(c => c.companionId === selectedCompanion.value)
  if (searchQuery.value.trim()) {
    const kw = searchQuery.value.trim().toLowerCase()
    const name = companionStore.getCompanionById(selectedCompanion.value)?.name ?? ''
    list = list.filter(c => {
      const cname = companionStore.getCompanionById(c.companionId)?.name ?? ''
      const byName = cname.toLowerCase().includes(kw)
      return c.title.toLowerCase().includes(kw) || c.messages.some(m => m.content.toLowerCase().includes(kw)) || byName || (name && kw === name.toLowerCase())
    })
  }
  const now = new Date()
  if (selectedTime.value === 'today') list = list.filter(c => new Date(c.updatedAt).toDateString() === now.toDateString())
  else if (selectedTime.value === 'week') list = list.filter(c => +new Date(c.updatedAt) >= now.getTime() - 7 * 86400000)
  else if (selectedTime.value === 'month') list = list.filter(c => +new Date(c.updatedAt) >= now.getTime() - 30 * 86400000)
  return list
})

const groupedConversations = computed(() => {
  const groups: { label: string; hint: string; items: Conv[] }[] = []
  const today = new Date().toDateString()
  const yesterday = new Date(Date.now() - 86400000).toDateString()
  for (const conv of filteredConversations.value) {
    const d = new Date(conv.updatedAt)
    const ds = d.toDateString()
    const label = ds === today ? '今天' : ds === yesterday ? '昨天' : `${d.getMonth() + 1} 月 ${d.getDate()} 日`
    const hint = ds === today || ds === yesterday ? `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}` : d.getFullYear() !== new Date().getFullYear() ? `${d.getFullYear()} 年` : ''
    const g = groups.find(x => x.label === label)
    if (g) g.items.push(conv)
    else groups.push({ label, hint, items: [conv] })
  }
  return groups
})

const tailText = computed(() => {
  const total = chatStore.conversations.length
  const shown = filteredConversations.value.length
  return hasFilter.value ? `筛选出 ${shown} / ${total} 段对话` : `已显示全部 ${total} 段对话`
})

const emptyTitle = computed(() => (hasFilter.value ? '没有符合条件的对话' : '还没有聊天记录'))
const emptyDescription = computed(() => (hasFilter.value ? '换个关键词，或者把筛选放宽看看。' : '挑一个伴侣聊几句，这里就会长起来。'))

const resetFilters = () => {
  searchQuery.value = ''
  selectedTime.value = 'all'
  selectedCompanion.value = 'all'
}

const pad2 = (n: number) => String(n).padStart(2, '0')

const getCompanionName = (id: string) => companionStore.getCompanionById(id)?.name || '伴侣'
const getCompanionTrait = (id: string) => companionStore.getCompanionById(id)?.personality || ''
const getCompanionAvatar = (id: string) => resolveCompanionAvatar(companionStore.getCompanionById(id)?.avatar || '')

const formatTime = (date: Date) => {
  const d = new Date(date)
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`
}

/** 第二行：最后一条消息，带发言人前缀（原型口径：我 / 伴侣名） */
const lastLineOf = (conv: Conv) => {
  const last = conv.messages[conv.messages.length - 1]
  if (!last) return getCompanionName(conv.companionId)
  const speaker = last.role === 'user' ? '我' : getCompanionName(conv.companionId)
  return `${speaker}：${last.content.trim()}`
}

const openConversation = (conv: Conv) => {
  chatStore.selectConversation(conv.id)
  router.push(`/chat/${conv.companionId}`)
}

/* ---------- 删除单段 ---------- */
const deleteTarget = ref<Conv | null>(null)
const deleting = ref(false)
const deleteError = ref('')

const askDelete = (conv: Conv) => {
  deleteError.value = ''
  deleteTarget.value = conv
}

const confirmDelete = async () => {
  const t = deleteTarget.value
  if (!t || deleting.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await chatStore.deleteConversation(t.id)
    toast.success('对话已删除')
    deleteTarget.value = null
  } catch (e) {
    deleteError.value = `删除失败：${(e as Error).message}`
  } finally {
    deleting.value = false
  }
}

/* ---------- 清空全部 ---------- */
const clearAllHistory = async () => {
  const targets = [...chatStore.conversations]
  const total = targets.length
  clearing.value = true
  let failed = 0
  for (const conv of targets) {
    try {
      await chatStore.deleteConversation(conv.id)
    } catch {
      failed += 1
    }
  }
  clearing.value = false
  showClearConfirm.value = false
  if (failed) toast.error(`${failed} 段对话删除失败，其余已删除`)
  else if (total > 0) toast.success(`已清空 ${total} 段对话`)
}

/* ---------- 导出 ---------- */
const exportAll = () => {
  if (!chatStore.conversations.length) {
    toast.info('还没有可导出的对话')
    return
  }
  const lines = chatStore.conversations.map(c => {
    const name = getCompanionName(c.companionId)
    return [`## ${name} · ${c.title}`, ...c.messages.map(m => `${m.role === 'user' ? '我' : name}：${m.content}`)].join('\n')
  })
  const blob = new Blob([lines.join('\n\n')], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `zhaomu-history-${new Date().toISOString().slice(0, 10)}.md`
  a.click()
  URL.revokeObjectURL(url)
  toast.success(`已导出 ${chatStore.conversations.length} 段对话`)
}
</script>

<style scoped>
.form-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: var(--sp-4);
  padding: 10px 12px;
  border: 1px solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: var(--fs-sm);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-5) 0;
}

.toolbar__search {
  flex: 1 1 280px;
  max-width: 400px;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-left: auto;
}

.chip {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 0 var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-pill);
  background: var(--bg-soft);
  color: var(--muted);
  font: inherit;
  font-size: var(--fs-sm);
  cursor: pointer;
  transition: all var(--dur) var(--ease);
}

.chip:hover {
  border-color: var(--line-strong);
}

.chip[aria-pressed='true'] {
  background: var(--ink);
  color: var(--on-ink);
  border-color: var(--ink);
}

.sort {
  display: inline-flex;
  align-items: center;
  min-height: 40px;
  padding: 0 var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  font: inherit;
  font-size: var(--fs-sm);
  color: var(--muted);
  background: var(--bg-soft);
  cursor: pointer;
}

.sort:hover {
  border-color: var(--line-strong);
  color: var(--text);
}

/* ---------- 分组 ---------- */
.groups {
  padding-bottom: var(--sp-6);
}

.group {
  margin-top: var(--sp-6);
}

.group__head {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding-bottom: var(--sp-2);
  border-bottom: 1px solid var(--line);
}

.group__label {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.14em;
  color: var(--muted-dim);
}

.group__count {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.group__head time {
  margin-left: auto;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.conv {
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-4) var(--sp-3);
  border-bottom: 1px solid var(--line-soft);
  border-radius: var(--r-sm);
  cursor: pointer;
  transition: background var(--dur) var(--ease);
}

.conv:hover,
.conv:focus-visible {
  background: var(--bg-soft);
  outline: none;
}

.conv__art {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  overflow: hidden;
  background: var(--bg-sunk);
  box-shadow: 0 0 0 1px var(--line);
}

/* 让 AvatarImage 填满容器，避免固定 size 与容器尺寸不一致造成偏位 */
.conv__art :deep(.avatar-img) {
  width: 100%;
  height: 100%;
}

.conv__main {
  min-width: 0;
}

.conv__top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--sp-2);
}

.conv__name {
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.4;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conv__trait {
  font-size: var(--fs-xs);
  color: var(--primary);
}

.conv__count {
  padding: 1px 8px;
  border-radius: var(--r-pill);
  background: var(--bg-hover);
  font-size: var(--fs-xs);
  color: var(--muted);
}

.conv__last {
  margin: 3px 0 0;
  font-size: var(--fs-sm);
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.conv__last b {
  color: var(--text);
  font-weight: 500;
}

.conv__side {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
}

.conv__time {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  white-space: nowrap;
}

.conv__go {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  color: var(--muted);
  background: var(--bg-soft);
}

.conv:hover .conv__go {
  border-color: var(--primary-line);
  color: var(--primary);
}

.opbtn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--muted-dim);
  cursor: pointer;
}

.opbtn:hover {
  color: var(--text-strong);
  background: var(--bg-hover);
}

.opbtn--warn:hover {
  color: var(--primary);
  background: var(--primary-soft);
}

.tail {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-6) 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.linkbtn {
  border: 0;
  background: transparent;
  color: var(--primary);
  font: inherit;
  cursor: pointer;
}

.linkbtn:hover {
  text-decoration: underline;
}

.linkbtn--warn {
  color: var(--danger);
}

.dialog-note {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--muted);
}

/* ---------- 响应式：统一 980 / 640 ---------- */
@media (max-width: 980px) {
  .chips {
    margin-left: 0;
  }
}

@media (max-width: 640px) {
  .conv {
    grid-template-columns: 44px minmax(0, 1fr);
  }

  .conv__art {
    width: 44px;
    height: 44px;
  }

  .conv__side {
    grid-column: 1 / -1;
    justify-content: flex-end;
  }
}
</style>
