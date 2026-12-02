<template>
  <AppShell footer-note="随笔仅你可见">
    <main class="shell">
      <PageHead eyebrow="Notes" title="我的随笔" lede="从对话里长出来的东西。有些是它整理的，有些是你自己写的。">
        <template #side>
          <BaseButton variant="ghost" size="sm" @click="exportMarkdown">导出为 Markdown</BaseButton>
          <BaseButton variant="ink" size="sm" @click="openComposer()">写一篇</BaseButton>
        </template>
      </PageHead>

      <div v-if="noteStore.error" class="form-error" role="alert">
        <AlertCircle :size="14" />
        <span>{{ noteStore.error }}</span>
      </div>

      <div class="layout">
        <!-- ===== 左：列表 ===== -->
        <aside class="sidelist">
          <div class="sidelist__head">
            <h2 class="sidelist__title">全部</h2>
            <span class="sidelist__n">{{ noteStore.notes.length }} 篇</span>
            <button type="button" class="iconbtn" aria-label="新建随笔" @click="openComposer()"><Plus :size="15" /></button>
          </div>

          <div class="sidelist__filter">
            <button
              v-for="f in SOURCE_FILTERS"
              :key="f.id"
              type="button"
              class="chip"
              :aria-pressed="sourceFilter === f.id"
              @click="sourceFilter = f.id"
            >
              {{ f.label }}
            </button>
            <button
              v-for="t in visibleTagChips"
              :key="t"
              type="button"
              class="chip"
              :aria-pressed="selectedTag === t"
              @click="selectedTag = selectedTag === t ? '全部' : t"
            >
              # {{ t }}
            </button>
          </div>

          <div class="sidelist__search">
            <BaseInput v-model="searchQuery" type="search" size="search" placeholder="搜索随笔…" aria-label="搜索随笔" />
          </div>

          <div v-if="noteStore.loading && noteStore.notes.length === 0" class="entries" aria-busy="true">
            <div v-for="n in 4" :key="n" class="entry">
              <SkeletonBlock width="72px" :height="12" />
              <SkeletonBlock width="80%" :height="16" />
              <SkeletonBlock :height="12" />
            </div>
          </div>

          <div v-else-if="filteredNotes.length === 0" class="sidelist__empty">
            <EmptyState :icon="searchQuery || sourceFilter !== 'all' || selectedTag !== '全部' ? 'search' : 'notebook'" :title="emptyTitle" :description="emptyDescription">
              <BaseButton v-if="searchQuery || sourceFilter !== 'all' || selectedTag !== '全部'" variant="quiet" size="sm" @click="resetFilters">查看全部</BaseButton>
              <BaseButton v-else variant="primary" size="sm" @click="openComposer()">写第一篇</BaseButton>
            </EmptyState>
          </div>

          <div v-else class="entries">
            <button
              v-for="n in filteredNotes"
              :key="n.id"
              type="button"
              class="entry"
              :aria-current="activeNote?.id === n.id"
              @click="activeId = n.id"
            >
              <div class="entry__date">{{ formatDate(n.updatedAt) }}<span v-if="n.conversationId" class="entry__from">它整理的</span></div>
              <p class="entry__title">{{ partsOf(n).title || n.content.slice(0, 30) }}</p>
              <p v-if="partsOf(n).body" class="entry__excerpt">{{ partsOf(n).body }}</p>
              <div v-if="n.tags.length" class="entry__meta">
                <span v-for="t in n.tags.slice(0, 3)" :key="t" class="entry__tag">{{ t }}</span>
              </div>
            </button>
          </div>
        </aside>

        <!-- ===== 右：阅读 ===== -->
        <article v-if="activeNote" class="article">
          <div class="article__top">
            <span class="article__date">{{ longDate(activeNote.updatedAt) }}</span>
            <span v-if="isFromChat(activeNote)" class="article__from"><Sparkles :size="11" />它整理的</span>
            <span v-else class="article__from article__from--me"><Pencil :size="11" />我写的</span>
            <div class="article__ops">
              <button type="button" class="opbtn" aria-label="编辑" @click="openComposer(activeNote)"><Pencil :size="15" /></button>
              <button type="button" class="opbtn opbtn--warn" aria-label="删除" @click="askDelete(activeNote)"><Trash2 :size="15" /></button>
            </div>
          </div>

          <h2>{{ partsOf(activeNote).title || '无标题' }}</h2>
          <p v-if="sourceLine(activeNote)" class="article__sub">{{ sourceLine(activeNote) }}</p>

          <div class="prose">
            <p v-for="(para, i) in bodyParagraphs(activeNote)" :key="i" :class="{ pull: i === 1 && para.length < 60 }">{{ para }}</p>
            <p v-if="!partsOf(activeNote).body" class="prose__empty">（这篇只有标题）</p>
          </div>

          <div class="article__foot">
            <div class="article__tags">
              <span v-for="t in activeNote.tags" :key="t" class="tag">{{ t }}</span>
            </div>
            <BaseButton variant="quiet" size="sm" @click="openComposer(activeNote)">编辑这篇</BaseButton>
          </div>
        </article>

        <article v-else class="article article--empty">
          <EmptyState icon="notebook" :title="emptyTitle" :description="emptyDescription" />
        </article>
      </div>
    </main>

    <!-- ===== 写 / 编辑 ===== -->
    <ModalDialog
      v-model="composerOpen"
      :title="editingNote ? '编辑随笔' : '写一篇新随笔'"
      :description="editingNote ? '改了之后只会影响这篇，不会动原对话。' : '标题占第一行，空一行后是正文。'"
      :width="560"
      :close-on-backdrop="!saving"
      :close-on-esc="!saving"
      @close="closeComposer"
    >
      <label class="field">
        <span>标题</span>
        <input v-model="draftTitle" type="text" class="field__input" placeholder="给这段想法起个标题" maxlength="60" />
      </label>
      <label class="field">
        <span>标签 <small>逗号分隔，最多 5 个；已有：{{ existingTagHint || '无' }}</small></span>
        <input v-model="editTags" type="text" class="field__input" placeholder="随笔, 日常" />
      </label>
      <label class="field">
        <span>记在谁名下 <small>可选</small></span>
        <select v-model="editCompanionId" class="field__input">
          <option value="">不关联</option>
          <option v-for="c in companionOptions" :key="c.id" :value="c.id">{{ companionOptionLabel(c) }}</option>
        </select>
      </label>
      <label class="field">
        <span>正文</span>
        <textarea v-model="editBody" class="field__textarea" rows="8" placeholder="写点现在想留下的话…"></textarea>
      </label>
      <p v-if="saveError" class="form-error" role="alert">{{ saveError }}</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="saving" @click="closeComposer">取消</BaseButton>
        <BaseButton variant="ink" :disabled="!canSave || saving" @click="saveNote">{{ saving ? '保存中…' : '保存随笔' }}</BaseButton>
      </template>
    </ModalDialog>

    <!-- ===== 删除确认 ===== -->
    <ModalDialog
      :model-value="deleteTarget !== null"
      title="删除这篇随笔？"
      :description="deleteTarget ? `「${partsOf(deleteTarget).title || deleteTarget.content.slice(0, 30)}」` : ''"
      :width="420"
      @close="deleteTarget = null"
    >
      <p class="dialog-note">删掉之后无法恢复。如果它来自某段对话，原对话不受影响。</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="deletingId !== ''" @click="deleteTarget = null">取消</BaseButton>
        <BaseButton variant="danger" :disabled="deletingId !== ''" @click="confirmDelete">{{ deletingId ? '删除中…' : '删除' }}</BaseButton>
      </template>
    </ModalDialog>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { AlertCircle, Pencil, Plus, Sparkles, Trash2 } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import PageHead from '@/components/shell/PageHead.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import { useToast } from '@/composables/useToast'
import { useNoteStore } from '@/stores/note'
import { useCompanionStore } from '@/stores/companion'
import { splitNoteContent } from '@/lib/note'
import type { Note } from '@/types'

const noteStore = useNoteStore()
const companionStore = useCompanionStore()
const toast = useToast()

const SOURCE_FILTERS = [
  { id: 'all', label: '全部' },
  { id: 'ai', label: '它整理的' },
  { id: 'me', label: '我写的' },
] as const

const searchQuery = ref('')
const selectedTag = ref('全部')
const sourceFilter = ref<'all' | 'ai' | 'me'>('all')
const activeId = ref('')

const isFromChat = (note: Note) => Boolean(note.conversationId)

/* ---------- 内容拆分（缓存） ---------- */
const partsCache = new Map<string, { title: string; body: string }>()
const partsOf = (note: Note) => {
  const key = `${note.id}::${note.content}`
  let parts = partsCache.get(key)
  if (!parts) {
    parts = splitNoteContent(note.content)
    if (partsCache.size > 200) partsCache.clear()
    partsCache.set(key, parts)
  }
  return parts
}

const bodyParagraphs = (note: Note) =>
  partsOf(note).body.split(/\n+/).map(p => p.trim()).filter(Boolean)

const getCompanionName = (id: string) => companionStore.getCompanionById(id)?.name || ''

const sourceLine = (note: Note) => {
  const name = note.companionId ? getCompanionName(note.companionId) : ''
  if (note.conversationId) return name ? `来自和${name}的对话` : '来自和伴侣的对话'
  return name ? `记在${name}名下` : ''
}

/* ---------- 筛选 ---------- */
const filteredNotes = computed(() => {
  let notes = noteStore.notes
  if (sourceFilter.value === 'ai') notes = notes.filter(n => n.conversationId)
  else if (sourceFilter.value === 'me') notes = notes.filter(n => !n.conversationId)
  if (selectedTag.value !== '全部') notes = notes.filter(n => n.tags.includes(selectedTag.value))
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.trim().toLowerCase()
    notes = notes.filter(n => n.content.toLowerCase().includes(q) || n.tags.some(t => t.toLowerCase().includes(q)))
  }
  return notes
})

const activeNote = computed(() => filteredNotes.value.find(n => n.id === activeId.value) ?? filteredNotes.value[0] ?? null)

watch(
  () => filteredNotes.value.map(n => n.id).join(','),
  () => {
    if (!activeNote.value) activeId.value = ''
    else if (activeNote.value.id !== activeId.value) activeId.value = activeNote.value.id
  },
  { immediate: true },
)

const visibleTagChips = computed(() => noteStore.allTags.slice(0, 5))
const existingTagHint = computed(() => noteStore.allTags.slice(0, 6).join('、'))
const companionOptions = computed(() => companionStore.allCompanions)

const hasFilter = computed(() => Boolean(searchQuery.value) || sourceFilter.value !== 'all' || selectedTag.value !== '全部')
const emptyTitle = computed(() => (hasFilter.value ? '没有找到匹配的笔记' : '还没有笔记'))
const emptyDescription = computed(() =>
  hasFilter.value ? '换个关键词，或者看看其他标签。' : '聊到值得留下的句子，就从对话里存一条；也可以直接写。',
)

const resetFilters = () => {
  searchQuery.value = ''
  selectedTag.value = '全部'
  sourceFilter.value = 'all'
}

const companionOptionLabel = (c: { name: string; description: string }) => {
  const desc = c.description.trim()
  if (!desc) return c.name
  return `${c.name} · ${desc.length > 12 ? `${desc.slice(0, 12)}…` : desc}`
}

onMounted(async () => {
  await Promise.all([noteStore.loadNotes().catch(() => {}), companionStore.loadCompanions().catch(() => {})])
})

/* ---------- 写 / 编辑 ---------- */
const composerOpen = ref(false)
const editingNote = ref<Note | null>(null)
const draftTitle = ref('')
const editBody = ref('')
const editTags = ref('')
const editCompanionId = ref('')
const saving = ref(false)
const saveError = ref('')

const openComposer = (note?: Note) => {
  editingNote.value = note ?? null
  if (note) {
    const p = partsOf(note)
    draftTitle.value = p.title
    editBody.value = p.body
    editTags.value = note.tags.join(', ')
    editCompanionId.value = note.companionId ?? ''
  } else {
    draftTitle.value = ''
    editBody.value = ''
    editTags.value = ''
    editCompanionId.value = ''
  }
  saveError.value = ''
  composerOpen.value = true
}

const closeComposer = () => {
  if (saving.value) return
  composerOpen.value = false
  editingNote.value = null
  saveError.value = ''
}

const canSave = computed(() => Boolean(draftTitle.value.trim() || editBody.value.trim()) && !saving.value)

const parseTagInput = (raw: string) => [...new Set(raw.split(',').map(t => t.trim()).filter(Boolean))].slice(0, 5)

/** 标题 + 空行 + 正文 → content；标题为空时整体当正文 */
const composeContent = () => {
  const t = draftTitle.value.trim()
  const b = editBody.value.trim()
  if (t && b) return `${t}\n\n${b}`
  return t || b
}

const saveNote = async () => {
  if (!canSave.value) return
  saving.value = true
  saveError.value = ''
  const tagList = parseTagInput(editTags.value)
  const content = composeContent()
  const isEdit = Boolean(editingNote.value)
  try {
    if (editingNote.value) {
      await noteStore.updateNote(editingNote.value.id, { content, tags: tagList, companionId: editCompanionId.value })
    } else {
      await noteStore.addNote({ content, tags: tagList, companionId: editCompanionId.value || undefined })
    }
    composerOpen.value = false
    editingNote.value = null
    toast.success(isEdit ? '笔记已更新' : '笔记已保存')
  } catch (e) {
    saveError.value = `保存失败：${(e as Error).message}`
  } finally {
    saving.value = false
  }
}

/* ---------- 删除 ---------- */
const deleteTarget = ref<Note | null>(null)
const deletingId = ref('')

const askDelete = (note: Note) => {
  deleteTarget.value = note
}

const confirmDelete = async () => {
  const target = deleteTarget.value
  if (!target || deletingId.value) return
  deletingId.value = target.id
  try {
    await noteStore.deleteNote(target.id)
    toast.success('笔记已删除')
    deleteTarget.value = null
  } catch (e) {
    toast.error(`删除失败：${(e as Error).message}`)
  } finally {
    deletingId.value = ''
  }
}

/* ---------- 工具 ---------- */
const pad2 = (n: number) => String(n).padStart(2, '0')

const formatDate = (date: Date) => {
  const d = new Date(date)
  if (Number.isNaN(d.getTime())) return ''
  const now = new Date()
  const dayDiff = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime() - new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()) / 86400000)
  const time = `${pad2(d.getHours())}:${pad2(d.getMinutes())}`
  if (dayDiff === 0) return `今天 ${time}`
  if (dayDiff === 1) return `昨天 ${time}`
  const md = `${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`
  return d.getFullYear() === now.getFullYear() ? md : `${d.getFullYear()}-${md}`
}

const longDate = (date: Date) => {
  const d = new Date(date)
  return `${d.getFullYear()} 年 ${d.getMonth() + 1} 月 ${d.getDate()} 日`
}

/** 导出全部为 Markdown：纯前端 */
const exportMarkdown = () => {
  if (!noteStore.notes.length) {
    toast.info('还没有可导出的随笔')
    return
  }
  const md = noteStore.notes
    .map(n => {
      const p = partsOf(n)
      const head = p.title ? `# ${p.title}` : ''
      const meta = n.tags.length ? `> 标签：${n.tags.join('、')}` : ''
      return [head, meta, p.body].filter(Boolean).join('\n\n')
    })
    .join('\n\n---\n\n')
  const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `zhaomu-notes-${new Date().toISOString().slice(0, 10)}.md`
  a.click()
  URL.revokeObjectURL(url)
  toast.success(`已导出 ${noteStore.notes.length} 篇随笔`)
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

.layout {
  display: grid;
  grid-template-columns: 340px minmax(0, 1fr);
  gap: var(--sp-8);
  align-items: start;
  padding: var(--sp-6) 0 var(--sp-4);
}

/* ---------- 左侧列表 ---------- */
.sidelist {
  position: sticky;
  top: calc(var(--topbar-h, 64px) + var(--sp-4));
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  box-shadow: var(--shadow-1);
  overflow: hidden;
}

.sidelist__head {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-4) var(--sp-4) var(--sp-3);
  border-bottom: 1px solid var(--line);
}

.sidelist__title {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
}

.sidelist__n {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.sidelist__head .iconbtn {
  margin-left: auto;
}

.iconbtn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  color: var(--muted);
  background: var(--bg);
  cursor: pointer;
}

.iconbtn:hover {
  color: var(--primary);
  border-color: var(--primary-line);
}

.sidelist__filter {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: var(--sp-3);
  border-bottom: 1px solid var(--line-soft);
}

.sidelist__filter .chip {
  min-height: 34px;
  padding: 0 10px;
  font-size: var(--fs-xs);
}

.sidelist__search {
  padding: var(--sp-3);
  border-bottom: 1px solid var(--line-soft);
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

.entries {
  max-height: 540px;
  overflow-y: auto;
}

.entry {
  display: block;
  width: 100%;
  padding: var(--sp-4);
  border: 0;
  border-bottom: 1px solid var(--line-soft);
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: background var(--dur) var(--ease);
}

.entry:hover {
  background: var(--bg-hover);
}

.entry[aria-current='true'] {
  background: var(--primary-soft);
  box-shadow: inset 2px 0 0 var(--primary);
}

.entry__date {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.06em;
  color: var(--muted-dim);
}

.entry[aria-current='true'] .entry__date {
  color: var(--primary);
}

.entry__from {
  padding: 0 6px;
  border-radius: var(--r-pill);
  background: var(--accent-soft);
  color: var(--accent);
  font-family: var(--sans);
  letter-spacing: 0;
}

.entry__title {
  margin: 4px 0 0;
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  line-height: 1.4;
  color: var(--text-strong);
}

.entry__excerpt {
  margin: 4px 0 0;
  display: -webkit-box;
  font-size: var(--fs-xs);
  line-height: 1.6;
  color: var(--muted);
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.entry__meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.entry__tag {
  padding: 1px 7px;
  border-radius: var(--r-pill);
  background: var(--bg-hover);
}

.sidelist__empty {
  padding: var(--sp-4);
}

/* ---------- 右侧阅读 ---------- */
.article {
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  padding: var(--sp-10) var(--sp-12);
  box-shadow: var(--shadow-1);
}

.article--empty {
  padding: var(--sp-10);
}

.article__top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  padding-bottom: var(--sp-4);
  border-bottom: 1px solid var(--line-soft);
}

.article__date {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.08em;
  color: var(--muted-dim);
}

.article__from {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 10px;
  border-radius: var(--r-pill);
  background: var(--accent-soft);
  font-size: var(--fs-xs);
  color: var(--accent);
}

.article__from--me {
  background: var(--bg-hover);
  color: var(--muted);
}

.article__ops {
  display: flex;
  gap: 6px;
  margin-left: auto;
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

.article h2 {
  margin: var(--sp-6) 0 0;
  font-family: var(--serif);
  font-size: clamp(26px, 2.9vw, 36px);
  font-weight: 600;
  line-height: 1.32;
  color: var(--text-strong);
}

.article__sub {
  margin: var(--sp-3) 0 0;
  font-size: var(--fs-md);
  line-height: 1.7;
  color: var(--muted);
}

.prose {
  margin-top: var(--sp-6);
}

.prose p {
  margin: 0 0 var(--sp-5);
  font-family: var(--serif);
  font-size: var(--fs-md);
  line-height: 1.95;
  color: var(--text);
}

.prose .pull {
  margin: var(--sp-6) 0;
  padding: var(--sp-4) 0 var(--sp-4) var(--sp-5);
  border-left: 2px solid var(--primary);
  font-size: var(--fs-lg);
  line-height: 1.7;
  color: var(--text-strong);
}

.prose__empty {
  color: var(--muted-dim);
  font-size: var(--fs-sm);
}

.article__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  margin-top: var(--sp-8);
  padding-top: var(--sp-5);
  border-top: 1px solid var(--line-soft);
}

.article__tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.tag {
  padding: 3px 10px;
  border-radius: var(--r-pill);
  background: var(--bg-hover);
  font-size: var(--fs-xs);
  color: var(--muted);
}

.article__foot :deep(.btn) {
  margin-left: auto;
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

.field > span small {
  color: var(--muted-dim);
  font-size: var(--fs-xs);
}

.field__input,
.field__textarea {
  width: 100%;
  min-height: 42px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg);
  font: inherit;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field__textarea {
  padding: 10px 12px;
  line-height: 1.75;
  resize: vertical;
}

.field__input:focus,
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

  .sidelist {
    position: static;
  }

  .entries {
    max-height: 300px;
  }

  .article {
    padding: var(--sp-8) var(--sp-6);
  }
}

@media (max-width: 640px) {
  .article {
    padding: var(--sp-6) var(--sp-5);
  }

  .prose p {
    font-size: var(--fs-sm);
  }
}
</style>
