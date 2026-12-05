import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Memory, MemoryCategory, MemoryType } from '@/types'
import { aiFetch } from '@/lib/api'
import { useUserStore } from '@/stores/user'

/**
 * 记忆数据归属 = Python AI 服务（SQLite `user_memories`，P0-6 决策）。
 * 本轮只做「列表 + 新增」：Python 端没有 update / delete 端点，编辑删除为二期。
 */

const CACHE_KEY = 'ai-memories'

export const MEMORY_CATEGORIES: MemoryCategory[] = [
  { id: 'preference', name: '偏好', icon: '❤️' },
  { id: 'habit', name: '习惯', icon: '📝' },
  { id: 'important_date', name: '重要日期', icon: '📅' },
  { id: 'milestone', name: '里程碑', icon: '🏆' },
]

/** Python JWT 版记忆接口的单条结构；身份只来自 Authorization。 */
interface MemoryDto {
  id: string | number
  userId: string
  type?: string | null
  keyword?: string | null
  content?: string | null
  createdAt?: string | null
  companionId?: string | null
}

const MEMORY_TYPES: MemoryType[] = ['preference', 'habit', 'important_date', 'milestone']

/** Python 的 memoryType 是自由字符串（LangChain 工具会写 fact 等），统一映射到前端的 4 个分类 */
const normalizeType = (type?: string | null): MemoryType => {
  const value = (type || '').trim()
  if (MEMORY_TYPES.includes(value as MemoryType)) return value as MemoryType
  if (value === 'fact' || value === 'factual' || !value) return 'preference'
  return 'preference'
}

const toMemory = (dto: MemoryDto): Memory => ({
  id: String(dto.id),
  type: normalizeType(dto.type),
  content: dto.content || '',
  createdAt: dto.createdAt ? new Date(dto.createdAt) : new Date(),
  companionId: dto.companionId || undefined,
})

export const useMemoryStore = defineStore('memory', () => {
  const memories = ref<Memory[]>([])
  const loading = ref(false)
  const error = ref('')
  const fromCache = ref(false)

  const readCache = (): Memory[] => {
    const raw = localStorage.getItem(CACHE_KEY)
    if (!raw) return []
    try {
      const list = JSON.parse(raw)
      return Array.isArray(list)
        ? list.map((m: any) => ({
            id: String(m.id),
            type: normalizeType(m.type),
            content: m.content || '',
            createdAt: new Date(m.createdAt ?? Date.now()),
            companionId: m.companionId || undefined,
          }))
        : []
    } catch {
      localStorage.removeItem(CACHE_KEY)
      return []
    }
  }

  const writeCache = () => {
    try {
      localStorage.setItem(CACHE_KEY, JSON.stringify(memories.value.map(m => ({
        ...m,
        createdAt: m.createdAt.toISOString(),
      }))))
    } catch {
      // 缓存失败不影响主流程
    }
  }

  async function loadMemories(options: string | { keyword?: string; companionId?: string } = {}): Promise<void> {
    const filters = typeof options === 'string' ? { keyword: options } : options
    if (!useUserStore().isAuthenticated) {
      memories.value = []
      return
    }

    loading.value = true
    try {
      const params = new URLSearchParams()
      if (filters.keyword) params.set('keyword', filters.keyword)
      if (filters.companionId) params.set('companionId', filters.companionId)
      const suffix = params.size ? `?${params}` : ''
      let data = await aiFetch<{ memories?: MemoryDto[] }>(`/api/v1/memory${suffix}`)
      if (filters.companionId && (data?.memories?.length ?? 0) === 0) {
        const globalParams = new URLSearchParams()
        if (filters.keyword) globalParams.set('keyword', filters.keyword)
        data = await aiFetch<{ memories?: MemoryDto[] }>(`/api/v1/memory${globalParams.size ? `?${globalParams}` : ''}`)
      }
      memories.value = (data?.memories || []).map(toMemory)
      error.value = ''
      fromCache.value = false
      writeCache()
    } catch (e) {
      const cached = readCache()
      if (cached.length) {
        memories.value = cached
        fromCache.value = true
        error.value = `记忆加载失败，正在显示本地缓存：${(e as Error).message}`
      } else {
        error.value = `记忆加载失败：${(e as Error).message}`
      }
    } finally {
      loading.value = false
    }
  }

  /** 新增记忆：先写 Python，成功后插入本地列表；失败抛给调用方提示 */
  async function addMemory(data: Omit<Memory, 'id' | 'createdAt'>): Promise<Memory> {
    if (!useUserStore().isAuthenticated) throw new Error('未登录，无法保存记忆')

    const content = data.content.trim()
    const keyword = content.length <= 20 ? content : `${content.slice(0, 20)}...`
    const dto = await aiFetch<MemoryDto>('/api/v1/memory', {
      method: 'POST',
      body: { memoryType: data.type, keyword, content, companionId: data.companionId },
    })

    const memory = toMemory(dto)
    // Python 返回的 memoryType 可能被标准化，保留用户选择的分类更符合预期
    memory.type = data.type
    memories.value.unshift(memory)
    writeCache()
    return memory
  }

  /**
   * 编辑记忆。身份由 JWT 提供，后端校验归属。
   * 只有内容真变了才重建 keyword（与后端 update_user_memory 的口径一致）。
   */
  async function updateMemory(
    id: string,
    patch: { type?: MemoryType; content?: string; companionId?: string },
  ): Promise<Memory> {
    if (!useUserStore().isAuthenticated) throw new Error('未登录，无法修改记忆')

    const index = memories.value.findIndex(m => m.id === id)
    if (index === -1) throw new Error('记忆不存在或已被删除')

    const current = memories.value[index]
    const content = patch.content?.trim()
    const body: Record<string, unknown> = {}
    if (patch.companionId !== undefined) body.companionId = patch.companionId || null
    if (patch.type !== undefined) body.memoryType = patch.type
    if (content !== undefined) {
      body.content = content
      // 内容变了才重建 keyword，纯改分类不动它
      if (content !== current.content) {
        body.keyword = content.length <= 20 ? content : `${content.slice(0, 20)}...`
      }
    }

    const dto = await aiFetch<MemoryDto>(`/api/v1/memory/${id}`, {
      method: 'PUT',
      body,
    })

    const updated = toMemory(dto)
    // 同新增：保留用户选择的分类，Python 侧可能标准化了 memoryType
    if (patch.type !== undefined) updated.type = patch.type
    memories.value[index] = updated
    writeCache()
    return updated
  }

  /** 删除记忆。身份由 JWT 提供。 */
  async function deleteMemory(id: string): Promise<void> {
    if (!useUserStore().isAuthenticated) throw new Error('未登录，无法删除记忆')

    await aiFetch<{ id: number }>(`/api/v1/memory/${id}`, {
      method: 'DELETE',
    })

    memories.value = memories.value.filter(m => m.id !== id)
    writeCache()
  }

  const getCountByCategory = (type: MemoryType) =>
    memories.value.filter(m => m.type === type).length

  const filterByCategory = (category: string) => {
    if (category === 'all') return memories.value
    return memories.value.filter(m => m.type === category)
  }

  const searchMemories = (query: string) => {
    const lower = query.toLowerCase()
    return memories.value.filter(m => m.content.toLowerCase().includes(lower))
  }

  // 将记忆拼成提示词片段；ChatPage 当前由 Python LangChain 工具注入记忆，本函数保留给后续使用
  const getPersonalizedPrompt = () => {
    if (!memories.value.length) return ''
    const grouped: Record<string, string[]> = {}
    for (const m of memories.value) {
      ;(grouped[m.type] = grouped[m.type] || []).push(m.content)
    }
    const parts: string[] = []
    for (const [type, items] of Object.entries(grouped)) {
      const cat = MEMORY_CATEGORIES.find(c => c.id === type)
      parts.push(`${cat?.name ?? type}：${items.join('、')}`)
    }
    return `你了解关于用户的这些信息——${parts.join('；')}。请在对话中自然地体现这份了解。`
  }

  const totalCount = computed(() => memories.value.length)

  /** 按伴侣过滤的记忆派生；后端未带 companionId 时返回空数组，不填假数据 */
  const memoriesOf = (companionId: string) =>
    companionId ? memories.value.filter(m => m.companionId === companionId) : []

  return {
    memories,
    categories: MEMORY_CATEGORIES,
    loading,
    error,
    fromCache,
    totalCount,
    memoriesOf,
    loadMemories,
    getCountByCategory,
    filterByCategory,
    searchMemories,
    addMemory,
    updateMemory,
    deleteMemory,
    getPersonalizedPrompt,
  }
})
