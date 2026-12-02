/** 用户资料与近期动态 mock（对齐 User + profile 页缺口） */
export interface MockActivityItem {
  kind: '记忆' | '情绪' | '随笔' | '里程碑' | '日子'
  text: string
  time: string
}

const daysAgo = (n: number) => new Date(Date.now() - n * 86400e3).toISOString()

export const MOCK_USER = {
  id: 'u-demo',
  email: 'design.audit@test.local',
  name: '林明',
  avatar: null as string | null,
  createdAt: daysAgo(18),
}

export const MOCK_ACTIVITIES: MockActivityItem[] = [
  { kind: '记忆', text: '从对话里记住了「经常忘记吃早饭」和「午饭后需要走十分钟」。', time: '今天 09:45' },
  { kind: '情绪', text: '今天标了「疲惫」，连续两个会议。小暖先问了要不要喝口水。', time: '今天 09:41' },
  { kind: '随笔', text: '整理出了《三个通宵之后》，来自和小暖的近期对话。', time: '昨天 22:10' },
  { kind: '里程碑', text: '默契度到 82%，「小暖」成为聊得最多的伙伴。', time: '昨天 21:05' },
  { kind: '日子', text: '记下了 3 月 12 日的面试，提前一周开始提醒复习。', time: '上周三' },
]
