/** 记忆 mock（含可选 companionId，对应 docs/05 缺口第 3 行） */
export interface MockMemoryDto {
  id: string
  userId: string
  type: 'preference' | 'habit' | 'important_date' | 'milestone'
  keyword: string
  content: string
  createdAt: string
  companionId?: string
}

const daysAgo = (n: number) => new Date(Date.now() - n * 86400e3).toISOString()

export const MOCK_MEMORIES: MockMemoryDto[] = [
  {
    id: 'mem-1',
    userId: 'u-demo',
    type: 'habit',
    keyword: '经常忘记吃早饭',
    content: '经常忘记吃早饭，尤其在赶版本的那几天。',
    createdAt: daysAgo(0),
    companionId: 'preset-1',
  },
  {
    id: 'mem-2',
    userId: 'u-demo',
    type: 'habit',
    keyword: '午饭后走十分钟',
    content: '午饭后会走十分钟，一般在公司楼下那圈。',
    createdAt: daysAgo(0),
    companionId: 'preset-1',
  },
  {
    id: 'mem-3',
    userId: 'u-demo',
    type: 'important_date',
    keyword: '3 月 12 日面试',
    content: '3 月 12 日有一场面试，很重要，提前一周开始复习。',
    createdAt: daysAgo(5),
    companionId: 'preset-2',
  },
  {
    id: 'mem-4',
    userId: 'u-demo',
    type: 'preference',
    keyword: '先说我明白',
    content: '不喜欢被直接给建议，更希望先被听完。先说「我明白」，再谈怎么办。',
    createdAt: daysAgo(3),
    companionId: 'preset-1',
  },
  {
    id: 'mem-5',
    userId: 'u-demo',
    type: 'preference',
    keyword: '晚上十点后说实话',
    content: '晚上十点之后更容易说实话，白天多半在说「还好」。',
    createdAt: daysAgo(1),
    companionId: 'custom-night',
  },
  {
    id: 'mem-6',
    userId: 'u-demo',
    type: 'milestone',
    keyword: '第一份工作满两年',
    content: '第一份工作满两年，那天你自己提了一句，语气挺平静的。',
    createdAt: daysAgo(8),
    companionId: 'preset-3',
  },
  {
    id: 'mem-7',
    userId: 'u-demo',
    type: 'preference',
    keyword: '喜欢安静咖啡馆',
    content: '喜欢安静的咖啡馆，讨厌嘈杂的开放式会议室。',
    createdAt: daysAgo(2),
    companionId: 'preset-1',
  },
  {
    id: 'mem-8',
    userId: 'u-demo',
    type: 'important_date',
    keyword: '周五晚上不加班',
    content: '每周五晚上固定不安排加班，用来看电影或散步。',
    createdAt: daysAgo(14),
    companionId: 'preset-1',
  },
]
