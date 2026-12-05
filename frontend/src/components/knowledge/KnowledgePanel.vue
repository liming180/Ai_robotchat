<template>
  <section class="knowledge" aria-label="伴侣知识库">
    <div class="knowledge__head">
      <div>
        <p class="knowledge__label">知识库</p>
        <p class="knowledge__summary">{{ collections.length }} 个库 · {{ totalDocuments }} 篇文档 · {{ totalChunks }} 个切片</p>
      </div>
      <BaseButton v-if="!preset" variant="quiet" size="sm" :disabled="busy || !companionId" @click="createOpen = true">
        新建知识库
      </BaseButton>
    </div>
    <p v-if="preset" class="knowledge__note">预置伴侣仅可阅读系统知识库，不能创建个人库或修改文档。</p>
    <p v-if="error" class="knowledge__error" role="alert">{{ error }} <button type="button" @click="load">重试</button></p>
    <p v-if="loading && collections.length === 0" class="knowledge__empty">正在读取知识库…</p>
    <p v-else-if="collections.length === 0 && !error" class="knowledge__empty">还没有知识库。{{ preset ? '系统尚未为这个伴侣配置公开知识。' : '可以创建一个，再上传文档或手动录入。' }}</p>

    <div v-else class="knowledge__collections">
      <article v-for="collection in collections" :key="collection.id" class="knowledge__collection">
        <button type="button" class="knowledge__select" :aria-expanded="selectedId === collection.id" @click="selectCollection(collection.id)">
          <strong>{{ collection.name }}</strong>
          <span>{{ collection.documentCount }} 篇文档 · {{ collection.chunkCount }} 个切片</span>
          <small v-if="collection.description">{{ collection.description }}</small>
          <small v-if="isReadOnly(collection)">系统知识库 · 只读</small>
        </button>
        <BaseButton v-if="!isReadOnly(collection)" variant="quiet" size="sm" :disabled="busy" @click="askDeleteCollection(collection)">删除</BaseButton>
      </article>
    </div>

    <section v-if="selectedCollection" class="knowledge__documents" aria-label="知识库文档">
      <div class="knowledge__subhead">
        <strong>{{ selectedCollection.name }}的文档</strong>
        <BaseButton variant="quiet" size="sm" :disabled="busy" @click="refreshDocuments">刷新状态</BaseButton>
      </div>
      <template v-if="!isReadOnly(selectedCollection)">
        <div class="knowledge__tools">
          <input ref="fileInput" type="file" accept=".md,.txt,.json" multiple class="knowledge__file" @change="upload" />
          <BaseButton variant="quiet" size="sm" :disabled="busy" @click="fileInput?.click()">{{ uploading ? '上传处理中…' : '上传文档' }}</BaseButton>
          <BaseButton variant="quiet" size="sm" :disabled="busy" @click="manualOpen = true">手动录入</BaseButton>
          <span>支持 md / txt / json</span>
        </div>
      </template>
      <p v-if="documents.length === 0" class="knowledge__empty">这个知识库还没有文档。</p>
      <article v-for="doc in documents" v-else :key="doc.id" class="knowledge__document">
        <div><strong>{{ doc.title }}</strong><span>{{ statusText(doc) }} · {{ doc.chunkCount }} 个切片</span><small v-if="doc.errorMsg">{{ doc.errorMsg }}</small></div>
        <BaseButton v-if="!isReadOnly(selectedCollection)" variant="quiet" size="sm" :disabled="busy" @click="deleteTarget = { kind: 'document', id: doc.id, name: doc.title }">删除</BaseButton>
      </article>
    </section>

    <section v-if="allowRetrieve" class="knowledge__retrieve">
      <div class="knowledge__subhead"><strong>检索测试</strong><span>首次检索可能较慢，最长等待约 20 秒</span></div>
      <textarea v-model="query" rows="2" placeholder="输入一个问题，检查知识库能否找到相关内容" aria-label="知识库检索问题" />
      <BaseButton variant="ink" size="sm" :disabled="busy || !query.trim() || collections.length === 0" @click="runRetrieve">{{ searching ? '检索中…' : '开始检索' }}</BaseButton>
      <p v-if="searchError" class="knowledge__error" role="alert">{{ searchError }}</p>
      <template v-if="result">
        <p class="knowledge__note">分数尺度：{{ result.scoreScale }} · 用时 {{ result.elapsedMs }} ms</p>
        <p v-if="result.chunks.length === 0" class="knowledge__empty">没有找到相关内容。请确认文档已完成处理，或换个问法。</p>
        <article v-for="(chunk, index) in result.chunks" v-else :key="index" class="knowledge__chunk">
          <div><strong>{{ chunk.documentTitle || '未命名文档' }}</strong><span>score {{ chunk.score }}</span></div>
          <p>{{ chunk.content }}</p>
        </article>
      </template>
    </section>

    <ModalDialog v-model="createOpen" title="新建知识库" description="知识库仅归属于当前伴侣。" :close-on-backdrop="!busy" :close-on-esc="!busy">
      <label class="knowledge__field"><span>名称</span><input v-model="newName" maxlength="100" placeholder="例如：项目资料" /></label>
      <label class="knowledge__field"><span>说明（可选）</span><textarea v-model="newDescription" rows="3" /></label>
      <p v-if="operationError" class="knowledge__error" role="alert">{{ operationError }}</p>
      <template #footer><BaseButton variant="ghost" :disabled="busy" @click="createOpen = false">取消</BaseButton><BaseButton variant="ink" :disabled="busy || !newName.trim()" @click="create">{{ busy ? '创建中…' : '创建' }}</BaseButton></template>
    </ModalDialog>
    <ModalDialog v-model="manualOpen" title="手动录入知识" :close-on-backdrop="!busy" :close-on-esc="!busy">
      <label class="knowledge__field"><span>标题</span><input v-model="manualTitle" maxlength="200" /></label>
      <label class="knowledge__field"><span>内容</span><textarea v-model="manualContent" rows="6" /></label>
      <p class="knowledge__note">提交后将在后台处理切片，可使用「刷新状态」查看进度。</p>
      <p v-if="operationError" class="knowledge__error" role="alert">{{ operationError }}</p>
      <template #footer><BaseButton variant="ghost" :disabled="busy" @click="manualOpen = false">取消</BaseButton><BaseButton variant="ink" :disabled="busy || !manualTitle.trim() || !manualContent.trim()" @click="addManual">{{ busy ? '处理中…' : '录入' }}</BaseButton></template>
    </ModalDialog>
    <ModalDialog :model-value="deleteTarget !== null" :title="`删除${deleteTarget?.kind === 'collection' ? '知识库' : '文档'}？`" description="删除后不可恢复，相关切片也会被清理。" :close-on-backdrop="!busy" :close-on-esc="!busy" @close="deleteTarget = null">
      <p>{{ deleteTarget?.name }}</p><p v-if="operationError" class="knowledge__error" role="alert">{{ operationError }}</p>
      <template #footer><BaseButton variant="ghost" :disabled="busy" @click="deleteTarget = null">取消</BaseButton><BaseButton variant="danger" :disabled="busy" @click="confirmDelete">{{ busy ? '删除中…' : '确认删除' }}</BaseButton></template>
    </ModalDialog>
  </section>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import BaseButton from '@/components/base/BaseButton.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import { useKnowledgeStore, type KnowledgeCollection, type KnowledgeDocument, type RetrieveResult } from '@/stores/knowledge'
import { useUserStore } from '@/stores/user'
import { useToast } from '@/composables/useToast'

const props = withDefaults(defineProps<{ companionId: string; preset?: boolean; allowRetrieve?: boolean }>(), { preset: false, allowRetrieve: false })
const store = useKnowledgeStore()
const userStore = useUserStore()
const toast = useToast()
const collections = computed(() => store.collections)
const documents = computed(() => store.documents)
const loading = computed(() => store.loading)
const error = computed(() => store.error)
const totalDocuments = computed(() => collections.value.reduce((sum, item) => sum + (item.documentCount || 0), 0))
const totalChunks = computed(() => collections.value.reduce((sum, item) => sum + (item.chunkCount || 0), 0))
const selectedId = ref('')
const selectedCollection = computed(() => collections.value.find(item => item.id === selectedId.value))
const createOpen = ref(false)
const manualOpen = ref(false)
const newName = ref('')
const newDescription = ref('')
const manualTitle = ref('')
const manualContent = ref('')
const fileInput = ref<HTMLInputElement | null>(null)
const uploading = ref(false)
const searching = ref(false)
const operationError = ref('')
const searchError = ref('')
const query = ref('')
const result = ref<RetrieveResult | null>(null)
const busy = computed(() => store.loading || uploading.value || searching.value || creating.value || deleting.value || addingManual.value)
const creating = ref(false)
const deleting = ref(false)
const addingManual = ref(false)
const deleteTarget = ref<{ kind: 'collection' | 'document'; id: string; name: string } | null>(null)
const isReadOnly = (collection: KnowledgeCollection) => props.preset || collection.createdBy === 'system' || (!!collection.createdBy && collection.createdBy !== userStore.userId)
const statusText = (doc: KnowledgeDocument) => doc.status === 'completed' ? '已完成' : doc.status === 'failed' ? '处理失败' : `处理中 ${doc.progress || 0}%`

async function load() { try { await store.loadCollections(props.companionId) } catch { /* store 已展示错误 */ } }
watch(() => props.companionId, () => { selectedId.value = ''; result.value = null; store.reset(); if (props.companionId) void load() }, { immediate: true })
async function selectCollection(id: string) {
  if (selectedId.value === id) { selectedId.value = ''; store.documents = []; return }
  selectedId.value = id
  try { await store.loadDocuments(id) } catch { /* store 已展示错误 */ }
}
async function create() {
  if (creating.value || props.preset || !newName.value.trim()) return
  creating.value = true; operationError.value = ''
  try {
    const created = await store.createCollection({ name: newName.value.trim(), description: newDescription.value.trim() || undefined, companionId: props.companionId })
    createOpen.value = false; newName.value = ''; newDescription.value = ''; toast.success('知识库已创建'); await selectCollection(created.id)
  } catch (e) { operationError.value = `创建失败：${(e as Error).message}` } finally { creating.value = false }
}
async function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? []); input.value = ''
  if (!files.length || !selectedId.value || uploading.value) return
  const invalid = files.find(file => !/\.(md|txt|json)$/i.test(file.name))
  if (invalid) { operationError.value = `${invalid.name} 格式不支持，仅支持 md / txt / json`; return }
  uploading.value = true; operationError.value = ''
  try { await store.uploadDocuments(selectedId.value, files); toast.success('文件已提交，正在后台处理'); await store.loadDocuments(selectedId.value) }
  catch (e) { operationError.value = `上传失败：${(e as Error).message}` } finally { uploading.value = false }
}
async function addManual() {
  if (!selectedId.value || addingManual.value || !manualTitle.value.trim() || !manualContent.value.trim()) return
  addingManual.value = true; operationError.value = ''
  try { await store.createDocument(selectedId.value, { title: manualTitle.value.trim(), content: manualContent.value.trim() }); manualOpen.value = false; manualTitle.value = ''; manualContent.value = ''; toast.success('知识已提交，正在后台处理'); await store.loadDocuments(selectedId.value) }
  catch (e) { operationError.value = `录入失败：${(e as Error).message}` } finally { addingManual.value = false }
}
function askDeleteCollection(collection: KnowledgeCollection) { deleteTarget.value = { kind: 'collection', id: collection.id, name: collection.name } }
async function confirmDelete() {
  if (!deleteTarget.value || deleting.value) return
  deleting.value = true; operationError.value = ''
  try {
    if (deleteTarget.value.kind === 'collection') { await store.deleteCollection(deleteTarget.value.id); selectedId.value = '' }
    else await store.deleteDocument(deleteTarget.value.id)
    deleteTarget.value = null; toast.success('已删除'); if (selectedId.value) await store.loadDocuments(selectedId.value)
  } catch (e) { operationError.value = `删除失败：${(e as Error).message}` } finally { deleting.value = false }
}
async function refreshDocuments() { if (selectedId.value) { await store.loadCollections(props.companionId); await store.loadDocuments(selectedId.value) } }
async function runRetrieve() {
  if (searching.value || !query.value.trim()) return
  searching.value = true; searchError.value = ''; result.value = null
  try { result.value = await store.retrieve(props.companionId, query.value.trim()) }
  catch (e) { searchError.value = `检索失败：${(e as Error).message}` } finally { searching.value = false }
}
</script>

<style scoped>
.knowledge { min-width: 0; color: var(--text); font-size: var(--fs-13); }
.knowledge__head, .knowledge__subhead, .knowledge__collection, .knowledge__document, .knowledge__chunk > div { display: flex; align-items: center; justify-content: space-between; gap: var(--sp-3); }
.knowledge__label { margin: 0 0 5px; color: var(--text-strong); font-weight: 700; }
.knowledge__summary, .knowledge__note, .knowledge__empty { margin: 6px 0; color: var(--muted); line-height: 1.65; }
.knowledge__note { font-size: var(--fs-12); }
.knowledge__error { padding: 9px 12px; border: 1px solid var(--danger-line, var(--line)); border-radius: var(--r-md); color: var(--danger); background: var(--danger-soft, var(--bg)); line-height: 1.6; }
.knowledge__error button { border: 0; color: inherit; background: transparent; text-decoration: underline; cursor: pointer; }
.knowledge__collections { display: grid; gap: var(--sp-2); margin: var(--sp-4) 0; }
.knowledge__collection { padding: var(--sp-3); border: 1px solid var(--line); border-radius: var(--r-md); background: var(--bg-soft); }
.knowledge__select { display: grid; flex: 1; min-width: 0; gap: 4px; border: 0; text-align: left; color: var(--text); background: transparent; cursor: pointer; }
.knowledge__select strong { overflow-wrap: anywhere; color: var(--text-strong); }
.knowledge__select span, .knowledge__select small, .knowledge__document span, .knowledge__document small, .knowledge__tools > span, .knowledge__subhead > span { color: var(--muted); font-size: var(--fs-12); }
.knowledge__documents, .knowledge__retrieve { display: grid; gap: var(--sp-3); margin-top: var(--sp-4); padding-top: var(--sp-4); border-top: 1px solid var(--line); }
.knowledge__tools { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-2); }
.knowledge__file { display: none; }
.knowledge__document { padding: var(--sp-2) 0; }
.knowledge__document > div { display: grid; min-width: 0; gap: 3px; }
.knowledge__document strong { overflow-wrap: anywhere; }
.knowledge__retrieve textarea, .knowledge__field input, .knowledge__field textarea { width: 100%; box-sizing: border-box; padding: 10px 12px; resize: vertical; border: 1px solid var(--line); border-radius: var(--r-md); color: var(--text); background: var(--bg-soft); font: inherit; }
.knowledge__field { display: grid; gap: 7px; margin-bottom: var(--sp-4); color: var(--text-strong); }
.knowledge__chunk { padding: var(--sp-3); border: 1px solid var(--line); border-radius: var(--r-md); background: var(--bg-soft); }
.knowledge__chunk p { margin: 8px 0 0; white-space: pre-wrap; overflow-wrap: anywhere; color: var(--muted); line-height: 1.65; }
.knowledge__chunk span { flex-shrink: 0; color: var(--muted); font-size: var(--fs-12); }
@media (max-width: 640px) { .knowledge__collection { align-items: flex-start; } .knowledge__subhead { align-items: flex-start; flex-direction: column; } }
</style>
