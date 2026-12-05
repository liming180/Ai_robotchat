<template>
  <AppShell footer-note="记忆仅你可见">
    <main class="shell">
      <PageHead eyebrow="Memory" title="记忆管理" lede="它记住的每一条，都来自你自己的对话。可以改，可以删，删了它就真的忘了。">
        <template #side>
          <BaseButton variant="ghost" size="sm" @click="exportMemories">导出记忆</BaseButton>
          <BaseButton variant="ink" size="sm" @click="openAdd">新增一条</BaseButton>
        </template>
      </PageHead>

      <div v-if="error" class="form-error" role="alert">
        <AlertCircle :size="14" />
        <span>{{ error }}</span>
      </div>

      <!-- ===== 概览 ===== -->
      <div class="overview" aria-label="记忆概览">
        <div class="ov"><div class="ov__num">{{ totalCount }}<small>条</small></div><span class="ov__label">总计</span></div>
        <div class="ov"><div class="ov__num">{{ countOf('preference') + countOf('habit') }}<small>条</small></div><span class="ov__label">偏好与习惯</span></div>
        <div class="ov"><div class="ov__num">{{ countOf('important_date') }}<small>条</small></div><span class="ov__label">重要日子</span></div>
        <div class="ov"><div class="ov__num">{{ countOf('milestone') }}<small>条</small></div><span class="ov__label">里程碑</span></div>
      </div>

      <div class="layout">
        <!-- ===== 左：分类 + 列表 ===== -->
        <div>
          <div class="toolbar">
            <button
              v-for="cat in chips"
              :key="cat.id"
              type="button"
              class="chip"
              :aria-pressed="selectedCategory === cat.id"
              @click="selectedCategory = cat.id"
            >
              {{ cat.name }} <span class="chip__n">{{ getMemoryCount(cat.id) }}</span>
            </button>
            <BaseInput v-model="searchQuery" type="search" size="search" placeholder="搜索记忆…" aria-label="搜索记忆" class="toolbar__search" />
          </div>

          <div v-if="loading && memories.length === 0" class="mems" aria-busy="true">
            <div v-for="n in 4" :key="n" class="mem mem--skel">
              <SkeletonBlock width="28px" :height="28" />
              <div class="mem__body">
                <SkeletonBlock :height="16" />
                <SkeletonBlock width="60%" :height="12" />
              </div>
            </div>
          </div>

          <EmptyState
            v-else-if="filteredMemories.length === 0"
            :icon="searchQuery || selectedCategory !== 'all' ? 'search' : 'brain'"
            :title="emptyTitle"
            :description="emptyDescription"
          >
            <BaseButton v-if="searchQuery || selectedCategory !== 'all'" variant="quiet" size="sm" @click="resetFilters">查看全部</BaseButton>
            <BaseButton v-else variant="primary" size="sm" @click="openAdd">手动记一条</BaseButton>
          </EmptyState>

          <div v-else class="mems">
            <article v-for="m in filteredMemories" :key="m.id" class="mem" :data-type="m.type">
              <span class="mem__icon"><component :is="categoryIcon(m.type)" :size="14" /></span>
              <div class="mem__body">
                <p class="mem__text">{{ m.content }}</p>
                <div class="mem__meta">
                  <span class="mem__tag">{{ categoryName(m.type) }}</span>
                  <span>{{ m.companionId ? companionName(m.companionId) : '全局记忆' }}</span>
                  <span>·</span>
                  <time>{{ formatDate(m.createdAt) }}</time>
                </div>
              </div>
              <div class="mem__ops">
                <button type="button" class="opbtn" title="编辑" aria-label="编辑" @click="openEdit(m)">
                  <Pencil :size="15" />
                </button>
                <button type="button" class="opbtn opbtn--warn" title="删除" aria-label="删除" @click="openDeleteDialog(m)">
                  <Trash2 :size="15" />
                </button>
              </div>
            </article>
          </div>
        </div>

        <!-- ===== 右：说明 ===== -->
        <aside>
          <div class="panel">
            <h2 class="panel__title">记忆构成</h2>
            <div class="bars">
              <div v-for="b in bars" :key="b.type" class="bar" :data-type="b.type">
                <div class="bar__top"><span>{{ b.name }}</span><span>{{ b.count }}</span></div>
                <div class="bar__track"><div class="bar__fill" :style="{ width: `${b.pct}%` }" /></div>
              </div>
            </div>
          </div>

          <div class="panel">
            <h2 class="panel__title">它是怎么记的</h2>
            <div class="howto">
              <div class="howto__row"><span class="howto__n">01</span><span>只从你的对话里提取，不读别的地方。</span></div>
              <div class="howto__row"><span class="howto__n">02</span><span>每条都能追溯到原伴侣，之后会回到那段对话。</span></div>
              <div class="howto__row"><span class="howto__n">03</span><span>删掉即彻底移除，之后不会再被提起。</span></div>
            </div>
          </div>
        </aside>
      </div>
    </main>

    <!-- ===== 新增 / 编辑 ===== -->
    <ModalDialog
      v-model="showForm"
      :title="editingId ? '编辑记忆' : '手动记一条'"
      :description="editingId ? '改了之后，伴侣下次就会按新的记。' : '新增内容为全局记忆，不会自动关联伴侣，也不会被自动改写或过期。'"
      :width="440"
      :close-on-backdrop="!saving"
      :close-on-esc="!saving"
      @close="cancelForm"
    >
      <label class="field">
        <span>分类</span>
        <select v-model="newMemory.type" class="field__select" aria-label="记忆分类">
          <option v-for="c in memoryCategories" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
      </label>
      <label class="field">
        <span>内容</span>
        <textarea v-model="newMemory.content" class="field__textarea" rows="3" placeholder="比如：不吃香菜，喜欢靠窗座位" aria-label="记忆内容" />
      </label>
      <p v-if="saveError" class="form-error" role="alert">{{ saveError }}</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="saving" @click="cancelForm">取消</BaseButton>
        <BaseButton variant="ink" :disabled="saving || !newMemory.content.trim()" @click="saveMemory">
          {{ saving ? '保存中…' : editingId ? '保存' : '记住' }}
        </BaseButton>
      </template>
    </ModalDialog>

    <!-- ===== 删除确认 ===== -->
    <ModalDialog
      :model-value="deleteTarget !== null"
      title="删除这条记忆？"
      :description="deleteTarget ? `「${deleteTarget.content.slice(0, 40)}${deleteTarget.content.length > 40 ? '…' : ''}」` : ''"
      :width="420"
      :close-on-backdrop="!deleting"
      :close-on-esc="!deleting"
      @close="closeDeleteDialog"
    >
      <p class="dialog-note">删掉之后它就真的忘了，无法恢复。</p>
      <p v-if="deleteError" class="form-error" role="alert">{{ deleteError }}</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="deleting" @click="closeDeleteDialog">取消</BaseButton>
        <BaseButton variant="danger" :disabled="deleting" @click="confirmDelete">{{ deleting ? '删除中…' : '删除' }}</BaseButton>
      </template>
    </ModalDialog>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { AlertCircle, Brain, CalendarDays, Check, Heart, Pencil, Sparkles, Trash2 } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import PageHead from '@/components/shell/PageHead.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import { useToast } from '@/composables/useToast'
import { useCompanionStore } from '@/stores/companion'
import { useMemoryStore } from '@/stores/memory'
import { useMemorySystem } from '@/composables/useMemorySystem'
import type { MemoryType } from '@/types'

const memoryStore = useMemoryStore()
const companionStore = useCompanionStore()
const toast = useToast()

const {
  memoryCategories,
  selectedCategory,
  searchQuery,
  showForm,
  saving,
  saveError,
  newMemory,
  editingId,
  deleteTarget,
  deleting,
  deleteError,
  filteredMemories,
  getMemoryCount,
  load,
  openAddForm,
  openEditForm,
  cancelForm,
  saveMemory: submitMemory,
  openDeleteDialog,
  closeDeleteDialog,
  confirmDelete: submitDelete,
  error,
  loading,
  memories,
} = useMemorySystem()

onMounted(() => {
  load().catch(() => {})
  if (companionStore.allCompanions.length === 0) companionStore.loadCompanions().catch(() => {})
})

const totalCount = computed(() => memoryStore.totalCount)

const chips = [{ id: 'all', name: '全部' }, ...memoryCategories]

const countOf = (type: MemoryType) => memoryStore.getCountByCategory(type)

const categoryIcon = (type: string) => {
  switch (type) {
    case 'preference': return Heart
    case 'habit': return Sparkles
    case 'important_date': return CalendarDays
    case 'milestone': return Check
    default: return Brain
  }
}

const categoryName = (type: MemoryType | string) => memoryCategories.find(c => c.id === type)?.name ?? String(type)

const companionName = (id: string) => companionStore.allCompanions.find(c => c.id === id)?.name ?? '伴侣'

const bars = computed(() => {
  const items: { type: MemoryType; name: string; count: number }[] = [
    { type: 'preference', name: '偏好', count: countOf('preference') },
    { type: 'habit', name: '习惯', count: countOf('habit') },
    { type: 'important_date', name: '日子', count: countOf('important_date') },
    { type: 'milestone', name: '里程碑', count: countOf('milestone') },
  ]
  const max = Math.max(1, ...items.map(i => i.count))
  return items.map(i => ({ ...i, pct: Math.round((i.count / max) * 100) }))
})

const emptyTitle = computed(() => (searchQuery.value || selectedCategory.value !== 'all' ? '没有找到匹配的记忆' : '还没有记忆'))
const emptyDescription = computed(() =>
  searchQuery.value || selectedCategory.value !== 'all'
    ? '换个关键词，或者切回「全部」看看。'
    : '聊几句之后它会自己记住值得记的事；也可以现在就手动记一条。',
)

const resetFilters = () => {
  searchQuery.value = ''
  selectedCategory.value = 'all'
}

const openAdd = () => openAddForm()
const openEdit = (m: { id: string; type: MemoryType; content: string }) => openEditForm(m as never)

const saveMemory = async () => {
  const isEdit = Boolean(editingId.value)
  await submitMemory()
  if (!saveError.value) toast.success(isEdit ? '记忆已更新' : '记忆已添加')
  else toast.error('保存失败，请重试')
}

const confirmDelete = async () => {
  await submitDelete()
  if (!deleteError.value) toast.success('记忆已删除')
  else toast.error('删除失败，请重试')
}

const formatDate = (date: Date) => {
  const diff = Date.now() - date.getTime()
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
  return date.toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' })
}

/** 导出为 JSON 文件：纯前端，不依赖后端 */
const exportMemories = () => {
  if (!memories.value.length) {
    toast.info('还没有可导出的记忆')
    return
  }
  const blob = new Blob([JSON.stringify(memories.value, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `zhaomu-memories-${new Date().toISOString().slice(0, 10)}.json`
  a.click()
  URL.revokeObjectURL(url)
  toast.success(`已导出 ${memories.value.length} 条记忆`)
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

/* ---------- 概览 ---------- */
.overview {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-top: var(--sp-6);
  padding: var(--sp-5) 0;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
}

.ov {
  padding: 0 var(--sp-6);
}

.ov + .ov {
  border-left: 1px solid var(--line-soft);
}

.ov__num {
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  line-height: 1.1;
  color: var(--text-strong);
}

.ov__num small {
  margin-left: 3px;
  font-family: var(--sans);
  font-size: var(--fs-sm);
  font-weight: 400;
  color: var(--muted-dim);
}

.ov__label {
  display: block;
  margin-top: 4px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 双栏 ---------- */
.layout {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
  gap: var(--sp-8);
  align-items: start;
  padding: var(--sp-8) 0 var(--sp-4);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
  padding-bottom: var(--sp-4);
}

.toolbar__search {
  margin-left: auto;
  min-width: 180px;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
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

.chip__n {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.chip[aria-pressed='true'] .chip__n {
  color: var(--on-ink);
  opacity: 0.72;
}

/* ---------- 记忆列表 ---------- */
.mems {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}

.mem {
  --mem-color: var(--accent);
  position: relative;
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) auto;
  gap: var(--sp-4);
  padding: var(--sp-4) var(--sp-5);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  box-shadow: var(--shadow-1);
  transition: border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}

.mem[data-type='preference'] { --mem-color: var(--accent); }
.mem[data-type='habit'] { --mem-color: var(--amber); }
.mem[data-type='important_date'] { --mem-color: var(--primary); }
.mem[data-type='milestone'] { --mem-color: var(--violet); }

.mem:hover {
  border-color: var(--line-strong);
  box-shadow: var(--shadow-2);
}

.mem--skel:hover {
  border-color: var(--line);
  box-shadow: var(--shadow-1);
}

.mem__icon {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-sm);
  background: color-mix(in srgb, var(--mem-color) 12%, transparent);
  color: var(--mem-color);
}

.mem__body {
  min-width: 0;
}

.mem__text {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.68;
  color: var(--text);
}

.mem__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.mem__tag {
  padding: 1px 8px;
  border-radius: var(--r-pill);
  background: color-mix(in srgb, var(--mem-color) 12%, transparent);
  color: var(--mem-color);
}

.mem__ops {
  display: flex;
  gap: 4px;
  align-self: start;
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

/* ---------- 右栏 ---------- */
.panel {
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  padding: var(--sp-5);
  box-shadow: var(--shadow-1);
}

.panel + .panel {
  margin-top: var(--sp-5);
}

.panel__title {
  margin: 0 0 var(--sp-4);
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
}

.bars {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.bar {
  --bar-color: var(--accent);
}

.bar[data-type='preference'] { --bar-color: var(--accent); }
.bar[data-type='habit'] { --bar-color: var(--amber); }
.bar[data-type='important_date'] { --bar-color: var(--primary); }
.bar[data-type='milestone'] { --bar-color: var(--violet); }

.bar__top {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
  margin-bottom: 6px;
  font-size: var(--fs-sm);
  color: var(--text);
}

.bar__top span:last-child {
  margin-left: auto;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.bar__track {
  height: 5px;
  border-radius: 999px;
  background: var(--bg-sunk);
  overflow: hidden;
}

.bar__fill {
  height: 100%;
  border-radius: 999px;
  background: var(--bar-color);
  transition: width 260ms var(--ease);
}

.howto {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}

.howto__row {
  display: flex;
  gap: var(--sp-3);
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--muted);
}

.howto__n {
  flex: 0 0 auto;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--primary);
  padding-top: 2px;
}

/* ---------- 表单 ---------- */
.field {
  display: block;
  margin-bottom: var(--sp-4);
}

.field > span {
  display: block;
  margin-bottom: 6px;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field__select,
.field__textarea {
  width: 100%;
  min-height: 42px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font: inherit;
  font-size: var(--fs-sm);
}

.field__textarea {
  padding: 10px 12px;
  line-height: 1.7;
  resize: vertical;
}

.field__select:focus,
.field__textarea:focus {
  outline: none;
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.dialog-note {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--muted);
}

/* ---------- 响应式：统一 980 / 640 ---------- */
@media (max-width: 980px) {
  .layout {
    grid-template-columns: 1fr;
  }

  .overview {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-5) 0;
  }

  .ov:nth-child(odd) {
    border-left: 0;
  }

  .ov:nth-child(3),
  .ov:nth-child(4) {
    border-top: 1px solid var(--line-soft);
    padding-top: var(--sp-5);
  }

  .toolbar__search {
    margin-left: 0;
    width: 100%;
  }
}

@media (max-width: 640px) {
  .mem {
    grid-template-columns: 24px minmax(0, 1fr);
    padding: var(--sp-4);
  }

  .mem__icon {
    width: 24px;
    height: 24px;
  }

  .mem__ops {
    grid-column: 2;
    justify-content: flex-end;
  }
}
</style>
