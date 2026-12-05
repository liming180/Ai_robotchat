import { defineStore } from 'pinia'
import { ref } from 'vue'
import { javaFetch } from '@/lib/api'

export interface KnowledgeCollection {
  id: string
  name: string
  description?: string | null
  companionId?: string | null
  documentCount: number
  chunkCount: number
  status: string
  createdBy?: string | null
}

export interface KnowledgeDocument {
  id: string
  collectionId: string
  title: string
  status: string
  progress: number
  chunkCount: number
  errorMsg?: string | null
}

export interface RetrievedChunk {
  content: string
  score: number
  documentTitle?: string | null
}

export interface RetrieveResult {
  chunks: RetrievedChunk[]
  elapsedMs: number
  scoreScale: string
}

interface Page<T> { items?: T[]; total?: number }

export const useKnowledgeStore = defineStore('knowledge', () => {
  const collections = ref<KnowledgeCollection[]>([])
  const documents = ref<KnowledgeDocument[]>([])
  const loading = ref(false)
  const error = ref('')

  async function loadCollections(companionId: string): Promise<KnowledgeCollection[]> {
    if (!companionId) { collections.value = []; return [] }
    loading.value = true
    error.value = ''
    try {
      const data = await javaFetch<Page<KnowledgeCollection>>(
        `/api/v1/knowledge/collections?companionId=${encodeURIComponent(companionId)}`,
      )
      collections.value = data?.items ?? []
      return collections.value
    } catch (e) {
      error.value = (e as Error).message || '知识库加载失败'
      throw e
    } finally { loading.value = false }
  }

  async function createCollection(input: { name: string; description?: string; companionId: string; chunkSize?: number; chunkOverlap?: number }) {
    const created = await javaFetch<KnowledgeCollection>('/api/v1/knowledge/collections', { method: 'POST', body: input })
    collections.value.push(created)
    return created
  }

  async function deleteCollection(id: string) {
    await javaFetch(`/api/v1/knowledge/collections/${encodeURIComponent(id)}`, { method: 'DELETE' })
    collections.value = collections.value.filter(item => item.id !== id)
    documents.value = []
  }

  async function loadDocuments(collectionId: string) {
    loading.value = true
    error.value = ''
    try {
      const data = await javaFetch<Page<KnowledgeDocument>>(`/api/v1/knowledge/collections/${encodeURIComponent(collectionId)}/documents`)
      documents.value = data?.items ?? []
      const collection = collections.value.find(item => item.id === collectionId)
      if (collection) {
        collection.documentCount = documents.value.length
        collection.chunkCount = documents.value.reduce((sum, doc) => sum + (doc.chunkCount || 0), 0)
      }
      return documents.value
    } catch (e) {
      error.value = (e as Error).message || '文档加载失败'
      throw e
    } finally { loading.value = false }
  }

  async function uploadDocuments(collectionId: string, files: File[]) {
    const form = new FormData()
    for (const file of files) form.append('files', file)
    return javaFetch<unknown>(`/api/v1/knowledge/collections/${encodeURIComponent(collectionId)}/documents/upload`, { method: 'POST', body: form })
  }

  async function createDocument(collectionId: string, input: { title: string; content: string }) {
    return javaFetch(`/api/v1/knowledge/collections/${encodeURIComponent(collectionId)}/documents/manual`, { method: 'POST', body: input })
  }

  async function deleteDocument(id: string) {
    await javaFetch(`/api/v1/knowledge/documents/${encodeURIComponent(id)}`, { method: 'DELETE' })
    documents.value = documents.value.filter(item => item.id !== id)
  }

  async function retrieve(companionId: string, query: string, topK = 5) {
    return javaFetch<RetrieveResult>('/api/v1/knowledge/retrieve', { method: 'POST', body: { companionId, query, topK } })
  }

  function reset() {
    collections.value = []
    documents.value = []
    error.value = ''
  }

  return { collections, documents, loading, error, loadCollections, createCollection, deleteCollection, loadDocuments, uploadDocuments, createDocument, deleteDocument, retrieve, reset }
})
