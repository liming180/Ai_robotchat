/** 消息记录 mock（对齐 ConversationDetailDto.MessageResponse） */
export interface MockMessageDto {
  id: string
  role: 'user' | 'assistant'
  content: string
  images?: string | null
  createdAt: string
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

export const MOCK_MESSAGES: Record<string, MockMessageDto[]> = {
  'c-warm-1': [
    { id: 'mw-1', role: 'user', content: '在吗', createdAt: minutesAgo(18) },
    { id: 'mw-2', role: 'user', content: '今天有点想聊聊', createdAt: minutesAgo(17) },
    { id: 'mw-3', role: 'assistant', content: '今天那个会开到几点？昨天你说要连着两场。', createdAt: minutesAgo(15) },
    { id: 'mw-4', role: 'user', content: '应该六点前能结束，但不确定。', createdAt: minutesAgo(13) },
    { id: 'mw-5', role: 'assistant', content: '那结束之后直接回家吧。你上次连轴转了两天，第二天整个人都散了。', createdAt: minutesAgo(12) },
    { id: 'mw-6', role: 'user', content: '嗯……其实我今天早上又忘了吃早饭。', createdAt: minutesAgo(10) },
    { id: 'mw-7', role: 'assistant', content: '我记得，上周三也是这样。要不现在先下去买点东西吃？哪怕只是一个面包，也比空着好。', createdAt: minutesAgo(9) },
    { id: 'mw-8', role: 'user', content: '好，那我下去一趟。', createdAt: minutesAgo(8) },
    { id: 'mw-9', role: 'assistant', content: '顺便多走两步，别拿回工位吃。你上次说午饭后出去走十分钟，那天状态明显好一些。', createdAt: minutesAgo(8) },
  ],
  'c-warm-2': [
    { id: 'mw2-1', role: 'user', content: '方案第三次被退回来了，我有点撑不住。', createdAt: yesterdayAt(22, 18) },
    { id: 'mw2-2', role: 'assistant', content: '嗯，先别急着想方案。你现在最想做什么？', createdAt: yesterdayAt(22, 19) },
    { id: 'mw2-3', role: 'user', content: '想什么都不做，就躺一会儿。', createdAt: yesterdayAt(22, 21) },
    { id: 'mw2-4', role: 'assistant', content: '那就躺一会儿。今天先不解决它，行吗。', createdAt: yesterdayAt(22, 22) },
    { id: 'mw2-5', role: 'user', content: '行。', createdAt: yesterdayAt(22, 23) },
    { id: 'mw2-6', role: 'assistant', content: '我在这儿。等你缓过来了，我们再一起拆那一版。', createdAt: yesterdayAt(22, 40) },
  ],
  'c-warm-3': [
    { id: 'mw3-1', role: 'user', content: '今天中午出去走了十分钟，回来感觉清醒多了。', createdAt: daysAgoAt(4, 13, 2) },
    { id: 'mw3-2', role: 'assistant', content: '我记得你说过这个方法。看来真的有用。', createdAt: daysAgoAt(4, 13, 4) },
    { id: 'mw3-3', role: 'user', content: '嗯，以后尽量每天走。', createdAt: daysAgoAt(4, 13, 6) },
    { id: 'mw3-4', role: 'assistant', content: '那我记下来了。下次你说累的时候，我会先问一句「今天走过了吗」。', createdAt: daysAgoAt(4, 13, 10) },
  ],
  'c-cool-1': [
    { id: 'mc-1', role: 'user', content: '那个改版原型我又推迟到下周再写了。', createdAt: minutesAgo(46) },
    { id: 'mc-2', role: 'assistant', content: '理由是什么？', createdAt: minutesAgo(44) },
    { id: 'mc-3', role: 'user', content: '总觉得细节还没想透，想再等等看。', createdAt: minutesAgo(43) },
    { id: 'mc-4', role: 'assistant', content: '你这周第三次说「再等等」了。先画一版丑的出来，比在脑子里完美一万倍。', createdAt: minutesAgo(42) },
  ],
  'c-cool-2': [
    { id: 'mc2-1', role: 'user', content: '周末想去个没去过的地方，有什么建议吗。', createdAt: daysAgoAt(3, 19, 58) },
    { id: 'mc2-2', role: 'assistant', content: '往北坐两站地铁，有个旧厂房改的书店。人少，光线好。', createdAt: daysAgoAt(3, 20, 2) },
    { id: 'mc2-3', role: 'user', content: '你怎么知道这种地方。', createdAt: daysAgoAt(3, 20, 4) },
    { id: 'mc2-4', role: 'assistant', content: '我记性好。去吧，回来告诉我值不值。', createdAt: daysAgoAt(3, 20, 5) },
  ],
  'c-qi-1': [
    { id: 'mq-1', role: 'assistant', content: '早，昨天的样式分支合了吗？', createdAt: minutesAgo(78) },
    { id: 'mq-2', role: 'user', content: '还没，差几个视口回归截图没跑完。', createdAt: minutesAgo(76) },
    { id: 'mq-3', role: 'assistant', content: '测试跑完了吗？跑完叫我一声，我帮你过一遍 390px 移动端布局。', createdAt: minutesAgo(75) },
  ],
  'c-smart-1': [
    { id: 'ms-1', role: 'user', content: '我们记忆系统的召回最近总觉得不太准，有时候会漏掉上周提过的事。', createdAt: yesterdayAt(22, 25) },
    { id: 'ms-2', role: 'assistant', content: '那我们先从向量库说起。召回率低通常有三个原因：切分粒度过粗、时间衰减权重没调好，或者关键词混合检索没开启。', createdAt: yesterdayAt(22, 28) },
    { id: 'ms-3', role: 'user', content: '确实，目前只用了纯向量相似度。', createdAt: yesterdayAt(22, 30) },
    { id: 'ms-4', role: 'assistant', content: '加上 BM25 做双路召回，再按「偏好 / 习惯 / 日子 / 里程碑」做元数据过滤，准确率能稳很多。', createdAt: yesterdayAt(22, 31) },
  ],
  'c-smart-2': [
    { id: 'ms2-1', role: 'user', content: '3 月 12 日那场面试，我该从哪儿开始准备？', createdAt: daysAgoAt(5, 20, 12) },
    { id: 'ms2-2', role: 'assistant', content: '先过一遍项目里你做过的取舍。面试官更在意你为什么这么选，不是你用了什么框架。', createdAt: daysAgoAt(5, 20, 15) },
    { id: 'ms2-3', role: 'user', content: '那我是不是该刷题。', createdAt: daysAgoAt(5, 20, 22) },
    { id: 'ms2-4', role: 'assistant', content: '基础题保持手感就行，别把时间全花在这。你的短板是讲不清楚决策过程。', createdAt: daysAgoAt(5, 20, 30) },
  ],
  'c-sweet-1': [
    { id: 'msw-1', role: 'assistant', content: '滴！晚间小甜上线报到～今天忙了一整天，有没有偷偷开心一下？', createdAt: yesterdayAt(21, 2) },
    { id: 'msw-2', role: 'user', content: '下午路过楼下买到了刚出炉的肉桂卷，算吗？', createdAt: yesterdayAt(21, 4) },
    { id: 'msw-3', role: 'assistant', content: '当然算啦！热乎乎的面包香可是治愈一切的魔法，今天的小确幸指标达标！', createdAt: yesterdayAt(21, 5) },
  ],
  'c-lan-1': [
    { id: 'ml-1', role: 'user', content: '想写一个关于冬末清晨出发去海边的短篇，但开头一直落不下来。', createdAt: yesterdayAt(18, 18) },
    { id: 'ml-2', role: 'assistant', content: '那个小镇的清晨，雾还没散。公交站牌上的铁皮挂着水珠，你先写这一粒水珠，别急着交代主角是谁。', createdAt: yesterdayAt(18, 22) },
  ],
  'c-night-1': [
    { id: 'mn-1', role: 'user', content: '今天一整天几乎没和任何人讲超过三句话。', createdAt: daysAgoAt(4, 23, 14) },
    { id: 'mn-2', role: 'assistant', content: '是不想说话，还是觉得说了也没人懂？', createdAt: daysAgoAt(4, 23, 16) },
    { id: 'mn-3', role: 'user', content: '大概就是累到不想解释前因后果了。', createdAt: daysAgoAt(4, 23, 19) },
    { id: 'mn-4', role: 'assistant', content: '嗯。那在我这里不用解释前因后果。你直接说结果，或者什么都不说也可以。然后呢？', createdAt: daysAgoAt(4, 23, 20) },
  ],
  'c-night-2': [
    { id: 'mn2-1', role: 'user', content: '睡不着。', createdAt: daysAgoAt(7, 2, 52) },
    { id: 'mn2-2', role: 'assistant', content: '嗯。窗外有声音吗。', createdAt: daysAgoAt(7, 2, 55) },
    { id: 'mn2-3', role: 'user', content: '有风，还有很远的地方在过车。', createdAt: daysAgoAt(7, 2, 58) },
    { id: 'mn2-4', role: 'assistant', content: '那就听着。不用逼自己睡着，躺着也算休息。', createdAt: daysAgoAt(7, 3, 5) },
  ],
  'c-bai-1': [
    { id: 'mb-1', role: 'user', content: '老白，这篇产品复盘的序言我写了六百字铺垫背景。', createdAt: daysAgoAt(6, 16, 10) },
    { id: 'mb-2', role: 'assistant', content: '引言这段可以再短两百字。直接从「我们在哪里摔了一跤」开始写，背景放到附录。', createdAt: daysAgoAt(6, 16, 14) },
  ],
}
