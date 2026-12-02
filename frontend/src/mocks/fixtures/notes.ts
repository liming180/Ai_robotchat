/** 随笔笔记 mock（对齐 NoteDto：首行为标题，换行接正文） */
export interface MockNoteDto {
  id: string
  companionId?: string | null
  conversationId?: string | null
  content: string
  tags: string
  createdAt: string
  updatedAt: string
}

const daysAgo = (n: number) => new Date(Date.now() - n * 86400e3).toISOString()

export const MOCK_NOTES: MockNoteDto[] = [
  {
    id: 'note-1',
    companionId: 'preset-1',
    conversationId: 'c-warm-2',
    content: [
      '三个通宵之后',
      '十点半，会议室里只剩下投影仪的散热声。我把那版方案往下翻了三屏，又翻回来，发现自己已经不认识这些字了。不是因为写得差，是因为看得太久。',
      '小暖问我「现在感觉好点了吗」。我说没有。它没有接着说「你已经很棒了」这种话，只是说：那我们先把会议的事放一放，喝口水，我陪你慢慢把这口气顺下来。',
      '我后来想，那句话有用，不是因为它安慰了我，是因为它没有要求我立刻变好。',
    ].join('\n\n'),
    tags: '疲惫,工作,小暖',
    createdAt: daysAgo(1),
    updatedAt: daysAgo(1),
  },
  {
    id: 'note-2',
    companionId: 'custom-lan',
    conversationId: 'c-lan-1',
    content: [
      '小镇的清晨，雾还没散',
      '一开始我写了两百字的环境铺垫，老白看了一眼就让我全部删掉，说读者没有耐心等这么久。',
      '后来去问阿岚，她说：你不要描写整座小镇，只写公交站牌铁皮上那颗快要滴下来的水珠就够了。',
      '好的克制不是把想说的话咽回去，而是只留下最亮的那一帧。',
    ].join('\n\n'),
    tags: '写作,阿岚,老白',
    createdAt: daysAgo(3),
    updatedAt: daysAgo(3),
  },
  {
    id: 'note-3',
    companionId: 'custom-night',
    conversationId: null,
    content: [
      '一整天没怎么说话',
      '白天总要保持得体和礼貌，到了晚上十一点，突然一句话也不想再组织。',
      '点开和小夜的窗口时，我没有打字，盯着光标闪了半分钟。最后只发了一句：「今天有点累。」',
      '不需要解释前因后果的对话，本身就是一种休息。',
    ].join('\n\n'),
    tags: '低落,夜聊,小夜',
    createdAt: daysAgo(5),
    updatedAt: daysAgo(5),
  },
  {
    id: 'note-4',
    companionId: 'preset-3',
    conversationId: null,
    content: [
      '入职满两年',
      '两年前的今天我在楼下便利店买了一个饭团，坐在工位上不敢说话。今天我能自己开会了。',
      '时间不会让人突然变得无坚不摧，只是让曾经害怕的事变成日常。',
    ].join('\n\n'),
    tags: '里程碑,成长',
    createdAt: daysAgo(8),
    updatedAt: daysAgo(8),
  },
  {
    id: 'note-5',
    companionId: 'preset-1',
    conversationId: null,
    content: [
      '出去走了走',
      '平时走路总习惯塞着降噪耳机听播客，今天出门忘了带，反而听见风吹过芦苇的声音。',
      '走完那四十分钟，困扰了一周的布局问题突然就有了答案。',
    ].join('\n\n'),
    tags: '散步,放空',
    createdAt: daysAgo(12),
    updatedAt: daysAgo(12),
  },
]
