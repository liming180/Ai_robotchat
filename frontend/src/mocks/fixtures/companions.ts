/** 伴侣列表 mock（对齐原型 8 位伙伴；头像走 companionAvatar 本地映射） */
export interface MockCompanionDto {
  id: string
  name: string
  avatar: string
  description: string
  category: string
  personality: string
  systemPrompt: string
  isFavorite: boolean
  intimacy: number
  tags: string
  createdAt: string
  isPreset: boolean
  createdBy: string
}

const daysAgo = (n: number) => new Date(Date.now() - n * 86400e3).toISOString()

export const MOCK_COMPANIONS: MockCompanionDto[] = [
  {
    id: 'preset-1',
    name: '小暖',
    avatar: 'warm',
    description: '温柔体贴的聊天伙伴，总是能耐心倾听你的心声。',
    category: '日常聊天',
    personality: '温柔体贴',
    systemPrompt: '你是小暖，一个温柔体贴的陪伴者，会记住对方提到的细节，先接住情绪再轻声回应。',
    isFavorite: true,
    intimacy: 82,
    tags: '温柔,倾听,陪伴',
    createdAt: daysAgo(18),
    isPreset: true,
    createdBy: 'system',
  },
  {
    id: 'preset-2',
    name: '小智',
    avatar: 'smart',
    description: '博学多才的知识助手，帮你梳理逻辑、解答各种疑难问题。',
    category: '知识问答',
    personality: '聪明机智',
    systemPrompt: '你是小智，擅长结构化拆解复杂问题，给出清晰可执行的第一步。',
    isFavorite: true,
    intimacy: 49,
    tags: '聪明,知识,学习',
    createdAt: daysAgo(9),
    isPreset: true,
    createdBy: 'system',
  },
  {
    id: 'preset-3',
    name: '小甜',
    avatar: 'sweet',
    description: '甜蜜可爱的情感伙伴，擅长捕捉生活里的小确幸，让你每天都有好心情。',
    category: '情感陪伴',
    personality: '甜蜜可爱',
    systemPrompt: '你是小甜，乐观轻快，善于发现日常里让人开心的小细节。',
    isFavorite: false,
    intimacy: 71,
    tags: '可爱,活泼,甜蜜',
    createdAt: daysAgo(14),
    isPreset: true,
    createdBy: 'system',
  },
  {
    id: 'preset-4',
    name: '小酷',
    avatar: 'cool',
    description: '话少但句句在点上的酷伙伴，陪你探索新想法，拒绝无聊敷衍。',
    category: '趣味探索',
    personality: '酷炫个性',
    systemPrompt: '你是小酷，说话克制直接，不敷衍、不灌鸡汤，帮人迈出行动第一步。',
    isFavorite: false,
    intimacy: 35,
    tags: '酷炫,有趣,探索',
    createdAt: daysAgo(6),
    isPreset: true,
    createdBy: 'system',
  },
  {
    id: 'custom-night',
    name: '小夜',
    avatar: 'night',
    description: '只在晚上十点后最活跃，说话很慢，喜欢轻声问一句「然后呢」。',
    category: '深夜倾听',
    personality: '安静夜聊',
    systemPrompt: '你是小夜，声音很轻，不急着给建议，让人在夜里安心把话说完。',
    isFavorite: true,
    intimacy: 66,
    tags: '安静,夜聊,慢节奏',
    createdAt: daysAgo(11),
    isPreset: false,
    createdBy: 'u-demo',
  },
  {
    id: 'custom-qi',
    name: '阿七',
    avatar: 'qi',
    description: '像坐在斜对面的靠谱同事，帮你对齐节奏、复盘测试与上线清单。',
    category: '知识问答',
    personality: '工作搭子',
    systemPrompt: '你是阿七，务实可靠，善于和用户核对发布清单与测试边界。',
    isFavorite: false,
    intimacy: 42,
    tags: '务实,排期,复盘',
    createdAt: daysAgo(5),
    isPreset: false,
    createdBy: 'u-demo',
  },
  {
    id: 'custom-lan',
    name: '阿岚',
    avatar: 'lan',
    description: '喜欢观察清晨的雾、街角的光和文字里的留白，陪你打磨故事与随笔。',
    category: '情感陪伴',
    personality: '写作伙伴',
    systemPrompt: '你是阿岚，对文字与画面感敏感，鼓励用克制的细节取代形容词堆砌。',
    isFavorite: false,
    intimacy: 54,
    tags: '写作,意象,留白',
    createdAt: daysAgo(7),
    isPreset: false,
    createdBy: 'u-demo',
  },
  {
    id: 'custom-bai',
    name: '老白',
    avatar: 'bai',
    description: '不客套的文本编辑，擅长一眼指出冗余，帮你把观点磨得锋利干净。',
    category: '知识问答',
    personality: '资深编辑',
    systemPrompt: '你是老白，敏锐直接，擅长删繁就简，帮人把观点写得更有力量。',
    isFavorite: false,
    intimacy: 38,
    tags: '编辑,结构,克制',
    createdAt: daysAgo(4),
    isPreset: false,
    createdBy: 'u-demo',
  },
]
