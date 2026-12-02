/**
 * 本地 mock 唯一出口。
 * - 开发环境（VITE_USE_MOCK !== 'false'）默认开启；
 * - 生产构建自动关闭（VITE_USE_MOCK 未设置即为 false）；
 * - 自动化测试可通过 window.__DISABLE_MOCK__ = true 临时关闭，以走真实请求或 Playwright 拦截。
 */
import type { FetchOptions } from '@/lib/api'
import { MOCK_COMPANIONS, type MockCompanionDto } from './fixtures/companions'
import { MOCK_CONVERSATIONS, type MockConversationDto } from './fixtures/conversations'
import { MOCK_MESSAGES, type MockMessageDto } from './fixtures/messages'
import { MOCK_MEMORIES, type MockMemoryDto } from './fixtures/memories'
import { MOCK_MOODS, type MockMoodDto } from './fixtures/moods'
import { MOCK_NOTES, type MockNoteDto } from './fixtures/notes'
import { MOCK_DEMO_REPLIES, MOCK_SUGGESTIONS } from './fixtures/history'
import { MOCK_ACTIVITIES, MOCK_USER, type MockActivityItem } from './fixtures/profile'

export type { MockActivityItem }

export const USE_MOCK =
  import.meta.env.VITE_USE_MOCK === 'true' ||
  (import.meta.env.DEV && import.meta.env.VITE_USE_MOCK !== 'false')

export const UNHANDLED_MOCK = Symbol('UNHANDLED_MOCK')

export function isMockEnabled(): boolean {
  if (!USE_MOCK) return false
  if (typeof window !== 'undefined' && (window as unknown as { __DISABLE_MOCK__?: boolean }).__DISABLE_MOCK__) {
    return false
  }
  return true
}

const clone = <T>(v: T): T => JSON.parse(JSON.stringify(v))

const state = {
  user: clone(MOCK_USER),
  companions: clone(MOCK_COMPANIONS) as MockCompanionDto[],
  conversations: clone(MOCK_CONVERSATIONS) as MockConversationDto[],
  messages: clone(MOCK_MESSAGES) as Record<string, MockMessageDto[]>,
  memories: clone(MOCK_MEMORIES) as MockMemoryDto[],
  moods: clone(MOCK_MOODS) as MockMoodDto[],
  notes: clone(MOCK_NOTES) as MockNoteDto[],
  activities: clone(MOCK_ACTIVITIES) as MockActivityItem[],
}

export function getMockActivities(): MockActivityItem[] {
  return state.activities
}

const parseBody = (raw: unknown): Record<string, unknown> => {
  if (!raw) return {}
  if (typeof raw === 'string') {
    try {
      return JSON.parse(raw) as Record<string, unknown>
    } catch {
      return {}
    }
  }
  if (typeof raw === 'object' && !(raw instanceof FormData)) {
    return raw as Record<string, unknown>
  }
  return {}
}

/** 模拟 Java 业务后端返回（已解包为 data 层） */
export async function mockJavaRequest<T>(path: string, options: FetchOptions = {}): Promise<T | typeof UNHANDLED_MOCK> {
  const method = (options.method || 'GET').toUpperCase()
  const [pathname, queryStr = ''] = path.split('?')
  const params = new URLSearchParams(queryStr)
  const body = parseBody(options.body)

  if (pathname === '/api/v1/auth/send-email-code' && method === 'POST') {
    return { sent: true, expiresIn: 300, code: '123456' } as T
  }

  if ((pathname === '/api/v1/auth/login' || pathname === '/api/v1/auth/register') && method === 'POST') {
    if (typeof body.email === 'string' && body.email.trim()) state.user.email = body.email.trim()
    if (typeof body.name === 'string' && body.name.trim()) state.user.name = body.name.trim()
    return {
      accessToken: 'mock-access-token',
      refreshToken: 'mock-refresh-token',
      tokenType: 'Bearer',
      user: clone(state.user),
    } as T
  }

  if (pathname === '/api/v1/users/me') {
    if (method === 'PUT') {
      if (typeof body.name === 'string') state.user.name = body.name
      if (typeof body.avatar === 'string') state.user.avatar = body.avatar || null
    }
    return clone(state.user) as T
  }

  if (pathname === '/api/v1/uploads' && method === 'POST') {
    const dataUrl = typeof body.dataUrl === 'string' ? body.dataUrl : ''
    return { url: dataUrl || 'warm' } as T
  }

  if (pathname === '/api/v1/companions') {
    if (method === 'POST') {
      const created: MockCompanionDto = {
        id: `custom-${Date.now()}`,
        name: String(body.name || '新伙伴'),
        avatar: String(body.avatar || 'warm'),
        description: String(body.description || ''),
        category: String(body.category || '日常聊天'),
        personality: String(body.personality || ''),
        systemPrompt: String(body.systemPrompt || ''),
        isFavorite: false,
        intimacy: 0,
        tags: String(body.tags || ''),
        createdAt: new Date().toISOString(),
        isPreset: false,
        createdBy: state.user.id,
      }
      state.companions.unshift(created)
      return clone(created) as T
    }
    let list = state.companions
    const cat = params.get('category')
    const fav = params.get('favorite')
    const search = params.get('search')?.trim().toLowerCase()
    if (cat) list = list.filter(c => c.category === cat)
    if (fav === 'true') list = list.filter(c => c.isFavorite)
    if (search) {
      list = list.filter(c =>
        c.name.toLowerCase().includes(search) ||
        c.description.toLowerCase().includes(search) ||
        c.tags.toLowerCase().includes(search),
      )
    }
    return clone(list) as T
  }

  const favMatch = pathname.match(/^\/api\/v1\/companions\/([^/]+)\/favorite$/)
  if (favMatch && method === 'PATCH') {
    const target = state.companions.find(c => c.id === favMatch[1])
    if (target) target.isFavorite = !target.isFavorite
    return { isFavorite: Boolean(target?.isFavorite) } as T
  }

  const intMatch = pathname.match(/^\/api\/v1\/companions\/([^/]+)\/intimacy$/)
  if (intMatch && method === 'PATCH') {
    const target = state.companions.find(c => c.id === intMatch[1])
    const amount = Number(body.amount || 2)
    if (target) target.intimacy = Math.min(100, target.intimacy + amount)
    return { intimacy: target?.intimacy ?? 0 } as T
  }

  const compMatch = pathname.match(/^\/api\/v1\/companions\/([^/]+)$/)
  if (compMatch) {
    const id = compMatch[1]
    const idx = state.companions.findIndex(c => c.id === id)
    if (method === 'GET') {
      return clone(state.companions[idx] ?? state.companions[0]) as T
    }
    if (method === 'PUT' && idx !== -1) {
      state.companions[idx] = {
        ...state.companions[idx],
        name: String(body.name ?? state.companions[idx].name),
        avatar: String(body.avatar ?? state.companions[idx].avatar),
        description: String(body.description ?? state.companions[idx].description),
        category: String(body.category ?? state.companions[idx].category),
        personality: String(body.personality ?? state.companions[idx].personality),
        systemPrompt: String(body.systemPrompt ?? state.companions[idx].systemPrompt),
        tags: String(body.tags ?? state.companions[idx].tags),
      }
      return clone(state.companions[idx]) as T
    }
    if (method === 'DELETE' && idx !== -1) {
      state.companions.splice(idx, 1)
      return null as T
    }
  }

  if (pathname === '/api/v1/chat/conversations') {
    if (method === 'POST') {
      const created: MockConversationDto = {
        id: `c-${Date.now()}`,
        companionId: String(body.companionId || 'preset-1'),
        title: String(body.title || '新对话'),
        updatedAt: new Date().toISOString(),
      }
      state.conversations.unshift(created)
      state.messages[created.id] = []
      return clone(created) as T
    }
    const cid = params.get('companionId')
    const list = cid ? state.conversations.filter(c => c.companionId === cid) : state.conversations
    return clone(list) as T
  }

  const msgMatch = pathname.match(/^\/api\/v1\/chat\/conversations\/([^/]+)\/messages$/)
  if (msgMatch && method === 'POST') {
    const convId = msgMatch[1]
    const list = state.messages[convId] || (state.messages[convId] = [])
    list.push({
      id: `m-${Date.now()}-${Math.random().toString(16).slice(2, 6)}`,
      role: body.role === 'assistant' ? 'assistant' : 'user',
      content: String(body.content || ''),
      images: typeof body.images === 'string' ? body.images : null,
      createdAt: new Date().toISOString(),
    })
    const conv = state.conversations.find(c => c.id === convId)
    if (conv) conv.updatedAt = new Date().toISOString()
    return null as T
  }

  const convDetailMatch = pathname.match(/^\/api\/v1\/chat\/conversations\/([^/]+)$/)
  if (convDetailMatch) {
    const convId = convDetailMatch[1]
    if (method === 'DELETE') {
      state.conversations = state.conversations.filter(c => c.id !== convId)
      delete state.messages[convId]
      return null as T
    }
    const conv = state.conversations.find(c => c.id === convId)
    return {
      id: convId,
      title: conv?.title || '新对话',
      companion: { id: conv?.companionId || 'preset-1' },
      messages: clone(state.messages[convId] || []),
    } as T
  }

  if (pathname === '/api/v1/notes') {
    if (method === 'POST') {
      const now = new Date().toISOString()
      const created: MockNoteDto = {
        id: `note-${Date.now()}`,
        companionId: typeof body.companionId === 'string' ? body.companionId : null,
        conversationId: typeof body.conversationId === 'string' ? body.conversationId : null,
        content: String(body.content || ''),
        tags: String(body.tags || ''),
        createdAt: now,
        updatedAt: now,
      }
      state.notes.unshift(created)
      return clone(created) as T
    }
    const cid = params.get('companionId')
    const items = cid ? state.notes.filter(n => n.companionId === cid) : state.notes
    return { items: clone(items), total: items.length, page: 1, pageSize: 50 } as T
  }

  const noteMatch = pathname.match(/^\/api\/v1\/notes\/([^/]+)$/)
  if (noteMatch) {
    const noteId = noteMatch[1]
    if (method === 'PUT') {
      const target = state.notes.find(n => n.id === noteId)
      if (target) {
        if (typeof body.content === 'string') target.content = body.content
        if (typeof body.tags === 'string') target.tags = body.tags
        if (body.companionId !== undefined) target.companionId = (body.companionId as string) || null
        target.updatedAt = new Date().toISOString()
      }
      return clone(target ?? state.notes[0]) as T
    }
    if (method === 'DELETE') {
      state.notes = state.notes.filter(n => n.id !== noteId)
      return null as T
    }
  }

  return UNHANDLED_MOCK
}

/** 模拟 Python AI 服务返回（已解包为 data 层） */
export async function mockAiRequest<T>(path: string, options: FetchOptions = {}): Promise<T | typeof UNHANDLED_MOCK> {
  const method = (options.method || 'GET').toUpperCase()
  const [pathname, queryStr = ''] = path.split('?')
  const params = new URLSearchParams(queryStr)
  const body = parseBody(options.body)

  if (pathname.startsWith('/api/v1/memory')) {
    if (pathname === '/api/v1/memory' && method === 'POST') {
      const created: MockMemoryDto = {
        id: `mem-${Date.now()}`,
        userId: String(body.userId || state.user.id),
        type: (body.memoryType as MockMemoryDto['type']) || 'preference',
        keyword: String(body.keyword || ''),
        content: String(body.content || ''),
        createdAt: new Date().toISOString(),
        companionId: typeof body.companionId === 'string' ? body.companionId : undefined,
      }
      state.memories.unshift(created)
      return clone(created) as T
    }
    const idMatch = pathname.match(/^\/api\/v1\/memory\/([^/]+)$/)
    if (idMatch && method === 'GET') {
      const kw = params.get('keyword')?.trim().toLowerCase()
      const list = kw
        ? state.memories.filter(m => m.content.toLowerCase().includes(kw) || m.keyword.toLowerCase().includes(kw))
        : state.memories
      return { memories: clone(list) } as T
    }
    if (idMatch && method === 'PUT') {
      const target = state.memories.find(m => m.id === idMatch[1])
      if (target) {
        if (typeof body.memoryType === 'string') target.type = body.memoryType as MockMemoryDto['type']
        if (typeof body.content === 'string') target.content = body.content
        if (typeof body.keyword === 'string') target.keyword = body.keyword
      }
      return clone(target ?? state.memories[0]) as T
    }
    if (idMatch && method === 'DELETE') {
      state.memories = state.memories.filter(m => m.id !== idMatch[1])
      return { id: idMatch[1] } as T
    }
  }

  if (pathname.startsWith('/api/v1/mood')) {
    if (pathname === '/api/v1/mood' && method === 'POST') {
      const created: MockMoodDto = {
        id: `md-${Date.now()}`,
        userId: String(body.userId || state.user.id),
        mood: String(body.mood || '平静'),
        score: Number(body.score || 6),
        note: String(body.note || ''),
        createdAt: new Date().toISOString(),
      }
      state.moods.unshift(created)
      return clone(created) as T
    }
    if (method === 'GET') {
      return { moods: clone(state.moods) } as T
    }
  }

  return UNHANDLED_MOCK
}

/** 模拟聊天流式输出与快捷建议 */
export function mockReplyForCompanion(companionId?: string | null): string {
  const pool = (companionId && MOCK_DEMO_REPLIES[companionId]) || MOCK_DEMO_REPLIES['preset-1']
  return pool[Math.floor(Math.random() * pool.length)]
}

export function getMockSuggestions(): string[] {
  return clone(MOCK_SUGGESTIONS)
}
