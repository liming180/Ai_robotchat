/** 情绪记录 mock（近 18 天动态回溯，保证任意月份打开都有当月情绪分布） */
export interface MockMoodDto {
  id: string
  userId: string
  mood: string
  score: number
  note: string
  createdAt: string
}

const dayAt = (daysAgo: number, h = 21, m = 15) => {
  const d = new Date()
  d.setDate(d.getDate() - daysAgo)
  d.setHours(h, m, 0, 0)
  return d.toISOString()
}

export const MOCK_MOODS: MockMoodDto[] = [
  { id: 'md-1', userId: 'u-demo', mood: '疲惫', score: 4, note: '方案又被退回，连着两个对齐会', createdAt: dayAt(0, 18, 20) },
  { id: 'md-2', userId: 'u-demo', mood: '平静', score: 6, note: '晚上和小智梳理了一遍检索方案', createdAt: dayAt(1, 22, 31) },
  { id: 'md-3', userId: 'u-demo', mood: '开心', score: 8, note: '下午买到刚出炉的肉桂卷，阳光正好', createdAt: dayAt(2, 16, 40) },
  { id: 'md-4', userId: 'u-demo', mood: '平静', score: 6, note: '常规工作日，晚上自己煮了番茄鸡蛋面', createdAt: dayAt(3, 20, 10) },
  { id: 'md-5', userId: 'u-demo', mood: '快乐', score: 8, note: '和老白改完序言后顺畅了好多', createdAt: dayAt(4, 17, 5) },
  { id: 'md-6', userId: 'u-demo', mood: '平静', score: 7, note: '和阿岚聊新故事，找回一点手感', createdAt: dayAt(5, 19, 30) },
  { id: 'md-7', userId: 'u-demo', mood: '难过', score: 4, note: '被删掉两小时写的序言，有点挫败', createdAt: dayAt(6, 16, 20) },
  { id: 'md-8', userId: 'u-demo', mood: '焦虑', score: 4, note: '睡不着，凌晨两点又改了一版交互稿', createdAt: dayAt(7, 2, 15) },
  { id: 'md-9', userId: 'u-demo', mood: '平静', score: 7, note: '入职满两年，独立带完两场跨组对齐', createdAt: dayAt(8, 20, 15) },
  { id: 'md-10', userId: 'u-demo', mood: '疲惫', score: 5, note: '开了四个会，嗓子有点哑', createdAt: dayAt(9, 21, 0) },
  { id: 'md-11', userId: 'u-demo', mood: '开心', score: 8, note: '和小暖聊了接下来三个月的计划', createdAt: dayAt(10, 21, 30) },
  { id: 'md-12', userId: 'u-demo', mood: '平静', score: 7, note: '在阳台晒太阳看完半本书', createdAt: dayAt(11, 15, 45) },
  { id: 'md-13', userId: 'u-demo', mood: '开心', score: 9, note: '沿着河边走了四十分钟，没戴耳机，风声很清楚', createdAt: dayAt(12, 17, 10) },
]
