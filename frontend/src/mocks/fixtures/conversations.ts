/** 会话列表 mock（对齐原型 11 段会话，覆盖今天 / 昨天 / 更早） */
export interface MockConversationDto {
  id: string
  companionId: string
  title: string
  updatedAt: string
}

const minutesAgo = (m: number) => new Date(Date.now() - m * 60e3).toISOString()
const yesterdayAt = (h: number, m: number) => {
  const d = new Date()
  d.setDate(d.getDate() - 1)
  d.setHours(h, m, 0, 0)
  return d.toISOString()
}
const daysAgoAt = (days: number, h: number, m: number) => {
  const d = new Date()
  d.setDate(d.getDate() - days)
  d.setHours(h, m, 0, 0)
  return d.toISOString()
}

export const MOCK_CONVERSATIONS: MockConversationDto[] = [
  { id: 'c-warm-1', companionId: 'preset-1', title: '今天的心情如何', updatedAt: minutesAgo(8) },
  { id: 'c-warm-2', companionId: 'preset-1', title: '方案被退回的那晚', updatedAt: yesterdayAt(22, 40) },
  { id: 'c-warm-3', companionId: 'preset-1', title: '午饭后的十分钟', updatedAt: daysAgoAt(4, 13, 10) },
  { id: 'c-cool-1', companionId: 'preset-4', title: '原型又推迟了', updatedAt: minutesAgo(42) },
  { id: 'c-cool-2', companionId: 'preset-4', title: '周末去哪', updatedAt: daysAgoAt(3, 20, 5) },
  { id: 'c-qi-1', companionId: 'custom-qi', title: '回归测试跑完了吗', updatedAt: minutesAgo(75) },
  { id: 'c-smart-1', companionId: 'preset-2', title: '记忆召回不准', updatedAt: yesterdayAt(22, 31) },
  { id: 'c-smart-2', companionId: 'preset-2', title: '面试前的准备', updatedAt: daysAgoAt(5, 20, 30) },
  { id: 'c-sweet-1', companionId: 'preset-3', title: '今天有没有开心一下', updatedAt: yesterdayAt(21, 5) },
  { id: 'c-lan-1', companionId: 'custom-lan', title: '小镇的清晨', updatedAt: yesterdayAt(18, 22) },
  { id: 'c-night-1', companionId: 'custom-night', title: '一整天没怎么说话', updatedAt: daysAgoAt(4, 23, 20) },
  { id: 'c-night-2', companionId: 'custom-night', title: '凌晨三点的窗外', updatedAt: daysAgoAt(7, 3, 5) },
  { id: 'c-bai-1', companionId: 'custom-bai', title: '复盘序言太长', updatedAt: daysAgoAt(6, 16, 14) },
]
