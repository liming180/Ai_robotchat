<template>
  <AppShell width="wide" footer-note="对话内容仅你可见">
    <!-- ===== Hero ===== -->
    <section class="hero">
      <div class="shell hero__in">
        <div class="hero__copy">
          <p class="eyebrow">ZHAOMU</p>
          <h1 class="h-xl">
            <span class="line">一个<em class="em-primary">会记住</em>你</span>
            <span class="line">每一句话的陪伴者</span>
          </h1>
          <p class="lede">
            从今天的天气到你上个月提过的那场面试，它都记着。多位性格不同的伴侣随时在线，也可以造一个只属于你的。
          </p>
          <div class="hero__actions">
            <BaseButton variant="ink" @click="startChat">开始聊天</BaseButton>
            <BaseButton variant="ghost" @click="router.push('/create')">创建专属伴侣</BaseButton>
          </div>
          <ul class="trust">
            <li>长期记忆，越聊越懂你</li>
            <li>支持文字与图片</li>
            <li>情绪轨迹可回看</li>
            <li>对话仅你可见</li>
          </ul>
        </div>

        <aside class="preview" aria-label="聊天预览">
          <div v-if="previewTabs.length > 1" class="preview__tabs">
            <button
              v-for="c in previewTabs"
              :key="c.id"
              type="button"
              class="preview__tab"
              :aria-pressed="activePreviewId === c.id"
              @click="switchPreview(c.id)"
            >
              {{ c.name }} · {{ c.personality.slice(0, 2) }}
            </button>
          </div>

          <div v-if="activeCompanion" class="preview__head">
            <span class="avatar avatar--md">
              <AvatarImage :src="resolveCompanionAvatar(activeCompanion.avatar)" :name="activeCompanion.name" :seed="activeCompanion.id" />
            </span>
            <div class="preview__who">
              <div class="preview__name">{{ activeCompanion.name }}</div>
              <div class="preview__status">
                <span class="dot-live" />
                <span>在线 · {{ activeCompanion.category }}</span>
              </div>
            </div>
            <span class="preview__sync">默契 {{ activeCompanion.intimacy }}%</span>
          </div>

          <div ref="bubblesEl" class="bubbles" aria-live="polite">
            <div
              v-for="(m, i) in previewMessages"
              :key="i"
              class="bubble"
              :class="m.from === 'me' ? 'bubble--me' : 'bubble--them'"
            >
              {{ m.text }}
            </div>
            <div v-if="previewReplying" class="bubble bubble--them bubble--typing">…</div>
          </div>

          <form class="composer" @submit.prevent="sendPreview">
            <input
              v-model="previewDraft"
              type="text"
              :placeholder="`和${activeCompanion?.name ?? ''}说点什么，按回车试聊…`"
              aria-label="试聊输入框"
            />
            <button type="submit" class="composer__send" aria-label="发送试聊" :disabled="previewReplying">
              <ArrowRight :size="16" />
            </button>
          </form>

          <div class="preview__foot">
            <span v-if="showMemCount"><b>已记住 {{ memoryStore.totalCount }} 条</b> 关于你的记忆</span>
            <router-link v-if="activeCompanion" class="preview__enter" :to="`/chat/${activeCompanion.id}`">
              进入完整对话 →
            </router-link>
            <router-link v-else to="/square">进入伴侣广场 →</router-link>
          </div>
        </aside>
      </div>
    </section>

    <!-- ===== 数字条（全部真实数据，缺数据时整格隐藏） ===== -->
    <section v-if="statItems.length" class="shell" aria-label="产品数据">
      <div class="stats" :class="`stats--${statItems.length}`">
        <div v-for="s in statItems" :key="s.label" class="stat">
          <div class="stat__num">{{ s.num }}<span>{{ s.unit }}</span></div>
          <div class="stat__label">{{ s.label }}</div>
          <div class="stat__note">{{ s.note }}</div>
        </div>
      </div>
    </section>

    <!-- ===== 四件事 ===== -->
    <section class="band">
      <div class="shell">
        <SectionHead
          kicker="它和普通聊天机器人的区别"
          title="四件事，比问答更深"
          desc="不是每次从零开始。你说过的话、当时的情绪、喜欢的东西，都成为下一次对话的起点。"
        />
        <div class="caps">
          <router-link v-for="(item, index) in capabilities" :key="item.title" class="cap" :to="item.to">
            <div class="cap__idx">{{ String(index + 1).padStart(2, '0') }}</div>
            <div>
              <div class="cap__title">{{ item.title }}</div>
              <div class="cap__sub">{{ item.sub }}</div>
            </div>
            <p class="cap__desc">{{ item.detail }}</p>
            <span class="cap__go">{{ item.go }} <ArrowRight :size="14" /></span>
          </router-link>
        </div>
      </div>
    </section>

    <!-- ===== 伴侣卡 ===== -->
    <section class="band">
      <div class="shell">
        <SectionHead kicker="今天想和谁聊" :title="presetCards.length ? '四位预置伴侣' : '可选伴侣'">
          <template #action>
            <BaseButton variant="quiet" size="sm" @click="router.push('/square')">查看全部 →</BaseButton>
          </template>
        </SectionHead>

        <div v-if="companionStore.loading && presetCards.length === 0" class="companions" aria-busy="true">
          <div v-for="n in 4" :key="n" class="card card--skel">
            <SkeletonBlock :height="172" />
            <div class="card__body">
              <SkeletonBlock width="96px" :height="22" />
              <SkeletonBlock :height="14" />
              <SkeletonBlock :height="14" />
              <SkeletonBlock :height="42" />
            </div>
          </div>
        </div>

        <EmptyState
          v-else-if="!companionStore.error && presetCards.length === 0"
          title="还没有可选的伴侣"
          description="去创建页造一位只属于你的伴侣吧。"
        >
          <BaseButton variant="primary" size="sm" @click="router.push('/create')">去创建</BaseButton>
        </EmptyState>

        <div v-else-if="presetCards.length" class="companions">
          <article v-for="c in presetCards" :key="c.id" class="card">
            <router-link class="card__cover" :style="coverStyle(c)" :to="`/chat/${c.id}`" :aria-label="`和${c.name}开始聊天`">
              <span class="card__art">
                <img :src="resolveCompanionAvatar(c.avatar)" :alt="c.name" />
              </span>
              <span class="card__tone">{{ c.personality }}</span>
            </router-link>
            <div class="card__body">
              <div class="card__who">
                <span class="card__name">{{ c.name }}</span>
                <span class="card__trait">{{ c.category }}</span>
              </div>
              <p class="card__desc">{{ c.description }}</p>
              <ul class="tags">
                <li v-for="tag in c.tags" :key="tag">{{ tag }}</li>
              </ul>
              <div class="card__foot">
                <div class="card__match"><span>默契</span><b>{{ c.intimacy }}%</b></div>
                <div class="meter"><i :style="{ width: `${Math.max(c.intimacy, 3)}%` }" /></div>
                <router-link class="card__cta" :to="`/chat/${c.id}`">
                  开始聊天 <span aria-hidden="true">→</span>
                </router-link>
              </div>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- ===== 三步 + CTA ===== -->
    <section class="band">
      <div class="shell">
        <SectionHead
          kicker="怎么开始"
          title="三步，十分钟内进入状态"
          desc="不用读文档，也不用先配置。第一句聊完，它就开始记了。"
        />
        <div class="steps">
          <div v-for="(step, index) in steps" :key="step.title" class="step">
            <div class="step__num">{{ String(index + 1).padStart(2, '0') }}</div>
            <h3>{{ step.title }}</h3>
            <p>{{ step.desc }}</p>
          </div>
        </div>

        <div class="closer">
          <div class="closer__text">
            <h2 class="h-lg">先聊一句，不收钱</h2>
            <p class="lede closer__lede">预置伴侣全部免费，创建自己的伴侣也不需要额外付费。</p>
          </div>
          <div class="closer__actions">
            <BaseButton variant="ink" @click="router.push('/square')">进入伴侣广场</BaseButton>
            <BaseButton variant="ghost" @click="router.push('/create')">先创建</BaseButton>
          </div>
        </div>
      </div>
    </section>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import SectionHead from '@/components/base/SectionHead.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { resolveCompanionAvatar } from '@/lib/companionAvatar'
import { useCompanionStore } from '@/stores/companion'
import { useMemoryStore } from '@/stores/memory'
import { useChatStore } from '@/stores/chat'
import { useNoteStore } from '@/stores/note'
import type { Companion } from '@/types'
import { mockReplyForCompanion, isMockEnabled } from '@/mocks'

const router = useRouter()
const companionStore = useCompanionStore()
const memoryStore = useMemoryStore()
const chatStore = useChatStore()
const noteStore = useNoteStore()

const mockEnabled = isMockEnabled()

/* ---------- 数据 ---------- */
companionStore.loadCompanions().catch(() => {})
if (mockEnabled) {
  memoryStore.loadMemories().catch(() => {})
  chatStore.loadConversations().catch(() => {})
  noteStore.loadNotes().catch(() => {})
}

/** 记忆数仅在 mock 或已真实加载到数据时展示，避免假数字 */
const showMemCount = computed(() => mockEnabled || memoryStore.totalCount > 0)

/** 数字条：全部来自真实 store，没数据的格不渲染，不编造默认值 */
const statItems = computed(() => {
  const items: { num: number | string; unit: string; label: string; note: string }[] = []
  if (companionStore.allCompanions.length > 0) {
    items.push({ num: companionStore.allCompanions.length, unit: '位', label: '可选伴侣', note: '开箱即用，也可自定义' })
  }
  if (showMemCount.value) {
    items.push({ num: memoryStore.totalCount, unit: '条', label: '已归档记忆', note: '偏好 / 习惯 / 日子 / 里程碑' })
  }
  if (chatStore.conversations.length > 0) {
    items.push({ num: chatStore.conversations.length, unit: '段', label: '进行中的会话', note: '接着上次继续聊' })
  }
  if (noteStore.notes.length > 0) {
    items.push({ num: noteStore.notes.length, unit: '篇', label: '随笔与故事', note: '对话里留下来的' })
  }
  return items
})

/** 首屏伴侣卡：优先 4 位预置，不足则用自定义补齐，最多 4 张 */
const presetCards = computed<Companion[]>(() => {
  const all = companionStore.allCompanions
  const presets = all.filter(c => c.isPreset)
  const customs = all.filter(c => !c.isPreset)
  return [...presets, ...customs].slice(0, 4)
})

/* ---------- 试聊窗 ---------- */
const PREVIEW_ORDER = ['preset-1', 'preset-2', 'custom-night']
const previewTabs = computed<Companion[]>(() => {
  const picked = PREVIEW_ORDER.map(id => companionStore.allCompanions.find(c => c.id === id)).filter(Boolean)
  return (picked.length ? picked : companionStore.allCompanions.slice(0, 3)) as Companion[]
})

const activePreviewId = ref('')
const activeCompanion = computed(() =>
  previewTabs.value.find(c => c.id === activePreviewId.value) ?? previewTabs.value[0],
)

watch(
  previewTabs,
  tabs => {
    if (tabs.length && !tabs.some(c => c.id === activePreviewId.value)) activePreviewId.value = tabs[0].id
  },
  { immediate: true },
)

type PreviewMsg = { from: 'me' | 'them'; text: string }
const previewMessagesByCid = ref<Record<string, PreviewMsg[]>>({})
const previewMessages = computed(() => previewMessagesByCid.value[activeCompanion.value?.id ?? ''] ?? [])
const previewReplying = ref(false)
const previewDraft = ref('')
const bubblesEl = ref<HTMLElement | null>(null)

const GREETINGS: Record<string, string> = {
  'preset-1': '今天面试怎么样？早上你说有点紧张，我一直记着这件事。',
  'preset-2': '刚看了你昨天提的那本书，有个想法想跟你对一下。',
  'custom-night': '这个点还没睡。今天过得怎么样，想从哪儿说起？',
}

const switchPreview = (id: string) => {
  activePreviewId.value = id
}

watch(
  activeCompanion,
  c => {
    if (!c) return
    const cid = c.id
    if (!previewMessagesByCid.value[cid]) {
      previewMessagesByCid.value = {
        ...previewMessagesByCid.value,
        [cid]: [{ from: 'them', text: GREETINGS[cid] ?? '我在呢，今天想聊点什么？' }],
      }
    }
  },
  { immediate: true },
)

const scrollBubbles = () => {
  nextTick(() => {
    const el = bubblesEl.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

const sendPreview = () => {
  const comp = activeCompanion.value
  const text = previewDraft.value.trim()
  if (!comp || !text || previewReplying.value) return
  const cid = comp.id
  previewMessagesByCid.value = {
    ...previewMessagesByCid.value,
    [cid]: [...(previewMessagesByCid.value[cid] ?? []), { from: 'me', text }],
  }
  previewDraft.value = ''
  previewReplying.value = true
  scrollBubbles()

  const reply = mockEnabled ? mockReplyForCompanion(cid) : `${comp.name}收到：「${text}」。去完整对话里继续聊吧。`
  window.setTimeout(() => {
    previewMessagesByCid.value = {
      ...previewMessagesByCid.value,
      [cid]: [...(previewMessagesByCid.value[cid] ?? []), { from: 'them', text: reply }],
    }
    previewReplying.value = false
    scrollBubbles()
  }, 460)
}

const startChat = () => {
  const c = activeCompanion.value
  router.push(c ? `/chat/${c.id}` : '/square')
}

/* ---------- 静态内容 ---------- */
const coverPalette: ReadonlyArray<readonly [string, string]> = [
  ['#e8b39c', '#c07a63'],
  ['#9fb6cd', '#5f768f'],
  ['#e9c88e', '#bd9555'],
  ['#a9a6d6', '#6663a0'],
  ['#8e9fb0', '#4b5b6b'],
]
const coverStyle = (c: Companion) => {
  const idx = Math.abs([...c.id].reduce((a, ch) => a + ch.charCodeAt(0), 0)) % coverPalette.length
  const pair: readonly [string, string] = coverPalette[idx]
  return { '--c1': pair[0], '--c2': pair[1] }
}

const capabilities = [
  { title: '长期记忆', sub: '记住了就不会忘', detail: '偏好、习惯、重要的日子、聊过的里程碑，跨四类归档，随时可以增删改。', to: '/memory', go: '去管理' },
  { title: '情绪感知', sub: '会读懂，也会回应', detail: '每天记一笔心情和强度，日历上就有一条自己的情绪轨迹，伴侣的回复也会跟着调整。', to: '/calendar', go: '看日历' },
  { title: '随笔与故事', sub: '对话里留得下来的', detail: '睡前故事、晨间随笔、随手写下的句子，标上标签就变成自己的笔记，不错过时间。', to: '/notes', go: '读随笔' },
  { title: '自定义人设', sub: '性格由你定', detail: '名字、头像、性格、说话方式、背景设定，还能挂一份知识库，让它真的懂你的领域。', to: '/create', go: '去创建' },
]

const steps = [
  { title: '挑一个，或者自己造一个', desc: '先在广场里挑个顺眼的，也可以直接去创建页，从名字和性格开始写。' },
  { title: '聊几句，让它认识你', desc: '第一次对话不用刻意。今天发生了什么、你随口提过的事，它自己会记住值得记的部分。' },
  { title: '回头看看积累了什么', desc: '记忆、情绪日历、随笔笔记这三处会慢慢长起来，变成只属于你的个人档案。' },
]
</script>

<style scoped>
/* ---------- Hero ---------- */
.hero {
  position: relative;
  overflow: hidden;
  padding: var(--sp-16) 0 var(--sp-12);
}

.hero::before {
  content: '';
  position: absolute;
  left: -8%;
  top: -30%;
  width: 760px;
  height: 760px;
  background: radial-gradient(circle, rgba(255, 139, 114, 0.17), rgba(255, 139, 114, 0) 66%);
  pointer-events: none;
}

.hero__in {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1.04fr) minmax(0, 0.96fr);
  gap: var(--sp-12);
  align-items: center;
}

.hero h1 {
  margin: 0;
}

.hero h1 .line {
  display: block;
}

.hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  margin-top: var(--sp-8);
}

.trust {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2) var(--sp-6);
  margin: var(--sp-6) 0 0;
  padding: 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  list-style: none;
}

.trust li {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.trust li::before {
  content: '';
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--accent);
}

/* ---------- 试聊窗 ---------- */
.preview {
  position: relative;
  min-width: 0;
  padding: var(--sp-5);
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-2);
}

.preview__tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: var(--sp-3);
}

.preview__tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: var(--r-pill);
  border: 1px solid var(--line);
  font-size: var(--fs-xs);
  color: var(--muted);
  background: var(--bg);
  font: inherit;
  font-size: var(--fs-xs);
  cursor: pointer;
  transition: all var(--dur) var(--ease);
}

.preview__tab[aria-pressed='true'] {
  background: var(--ink);
  color: var(--on-ink);
  border-color: var(--ink);
}

.preview__head {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding-bottom: var(--sp-4);
  border-bottom: 1px solid var(--line-soft);
}

.preview__who {
  min-width: 0;
}

.preview__name {
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.3;
}

.preview__status {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.dot-live {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
}

.preview__sync {
  margin-left: auto;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--primary);
  padding: 4px 10px;
  border: 1px solid var(--primary-line);
  border-radius: var(--r-pill);
  background: var(--primary-soft);
  white-space: nowrap;
}

.bubbles {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  padding: var(--sp-4) 0;
  height: 224px;
  overflow-y: auto;
}

.bubble {
  max-width: 88%;
  padding: 10px var(--sp-4);
  font-size: var(--fs-sm);
  line-height: 1.65;
  border-radius: var(--r-md);
}

.bubble--them {
  align-self: flex-start;
  background: var(--bg-hover);
  border-bottom-left-radius: var(--r-sm);
  color: var(--text);
}

.bubble--me {
  align-self: flex-end;
  background: var(--primary);
  color: var(--on-primary);
  border-bottom-right-radius: var(--r-sm);
}

.bubble--typing {
  opacity: 0.7;
}

.composer {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: 6px 6px 6px var(--sp-4);
  background: var(--bg-sunk);
  border: 1px solid var(--line-soft);
  border-radius: var(--r-md);
}

.composer input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: none;
  font: inherit;
  font-size: var(--fs-sm);
  color: var(--text-strong);
}

.composer input::placeholder {
  color: var(--muted-dim);
}

.composer input:focus {
  outline: none;
}

.composer__send {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: var(--r-sm);
  background: var(--ink);
  color: var(--on-ink);
  flex: 0 0 auto;
  cursor: pointer;
  transition: background var(--dur) var(--ease);
}

.composer__send:hover {
  background: var(--primary);
}

.composer__send:disabled {
  opacity: 0.6;
  cursor: default;
}

.preview__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2);
  margin-top: var(--sp-3);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.preview__foot b {
  font-weight: 600;
  color: var(--accent);
}

.preview__enter {
  color: var(--primary);
  font-weight: 500;
}

/* ---------- 数字条（轻量分隔式，不浮起白卡） ---------- */
.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  background: transparent;
  border-radius: 0;
  padding: 0;
  margin-top: 0;
  text-align: center;
}

.stats--2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.stats--3 {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.stat {
  padding: var(--sp-6) var(--sp-5);
}

.stat + .stat {
  border-left: 1px solid var(--line);
}

.stat__num {
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.1;
}

.stat__num span {
  margin-left: 3px;
  font-family: var(--sans);
  font-size: var(--fs-xs);
  font-weight: 400;
  color: var(--muted-dim);
}

.stat__label {
  margin-top: var(--sp-2);
  font-size: var(--fs-sm);
  color: var(--text);
}

.stat__note {
  margin-top: 2px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}


.band {
  padding-top: var(--sp-20);
}

/* ---------- 四件事 ---------- */
.caps {
  margin-top: var(--sp-2);
}

.cap {
  display: grid;
  grid-template-columns: 56px minmax(0, 14em) minmax(0, 1fr) auto;
  gap: var(--sp-6);
  align-items: center;
  padding: var(--sp-6) var(--sp-3);
  border-bottom: 1px solid var(--line-soft);
  border-radius: var(--r-sm);
  color: inherit;
  text-decoration: none;
  transition: background var(--dur) var(--ease);
}

.cap:hover {
  background: rgba(255, 255, 255, 0.8);
}

.cap__idx {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--primary);
  letter-spacing: 0.08em;
}

.cap__title {
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.4;
}

.cap__sub {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  margin-top: 4px;
}

.cap__desc {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.75;
  color: var(--muted);
}

.cap__go {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
  white-space: nowrap;
}

.cap:hover .cap__go {
  color: var(--primary);
}

/* ---------- 伴侣卡 ---------- */
.companions {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--sp-5);
  margin-top: var(--sp-8);
}

.card {
  display: flex;
  flex-direction: column;
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  box-shadow: var(--shadow-1);
  overflow: hidden;
  transition: transform var(--dur) var(--ease), box-shadow var(--dur) var(--ease), border-color var(--dur) var(--ease);
}

.card:hover {
  transform: translateY(-3px);
  border-color: var(--primary-line);
  box-shadow: var(--shadow-2);
}

.card--skel {
  overflow: hidden;
}

.card--skel:hover {
  transform: none;
  border-color: var(--line);
  box-shadow: var(--shadow-1);
}

.card__cover {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 172px;
  border-radius: var(--r-md) var(--r-md) 0 0;
  overflow: hidden;
  background:
    radial-gradient(120% 90% at 50% -10%, var(--c1), transparent 62%),
    linear-gradient(158deg, var(--c1), var(--c2));
}

.card__cover::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(255, 255, 255, 0.22) 0.6px, transparent 0.6px);
  background-size: 7px 7px;
  opacity: 0.5;
  mix-blend-mode: soft-light;
}

.card__art {
  position: relative;
  z-index: 1;
  width: 100px;
  height: 100px;
  border-radius: 50%;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.55), 0 0 0 9px rgba(255, 255, 255, 0.12), 0 12px 24px rgba(24, 20, 16, 0.2);
  transition: transform var(--dur) var(--ease);
}

.card:hover .card__art {
  transform: translateY(-2px) scale(1.03);
}

.card__art img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.card__tone {
  position: absolute;
  top: var(--sp-3);
  left: var(--sp-3);
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  font-size: var(--fs-xs);
  color: var(--text-strong);
  background: rgba(250, 247, 242, 0.92);
  border-radius: var(--r-pill);
}

.card__tone::before {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--primary);
}

.card__body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--sp-3);
  padding: var(--sp-5);
}

.card__who {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
}

.card__name {
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.3;
}

.card__trait {
  font-size: var(--fs-xs);
  color: var(--primary);
}

.card__desc {
  margin: 0;
  min-height: 3.4em;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted);
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.tags li {
  padding: 3px 9px;
  font-size: var(--fs-xs);
  color: var(--muted);
  background: var(--bg-hover);
  border-radius: var(--r-sm);
}

.card__foot {
  margin-top: auto;
  padding-top: var(--sp-2);
}

.card__match {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.card__match b {
  font-weight: 600;
  color: var(--primary);
}

.card__cta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  min-height: 42px;
  margin-top: var(--sp-3);
  padding: 0 var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  font-size: var(--fs-sm);
  color: var(--text);
  background: var(--bg-soft);
  text-decoration: none;
  transition: all var(--dur) var(--ease);
}

.card:hover .card__cta {
  border-color: transparent;
  background: var(--ink);
  color: var(--on-ink);
}

/* ---------- 三步 ---------- */
.steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--sp-8);
  margin-top: var(--sp-10);
}

.step__num {
  display: block;
  font-family: var(--serif);
  font-size: var(--fs-2xl);
  line-height: 1.24;
  color: transparent;
  -webkit-text-stroke: 1px var(--line-strong);
}

.step h3 {
  margin: var(--sp-4) 0 var(--sp-2);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.step p {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.75;
  color: var(--muted);
}

/* ---------- 收尾 ---------- */
.closer {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-6);
  margin-top: var(--sp-20);
  padding: var(--sp-10) var(--sp-12);
  background: var(--bg-tint);
  border: 1px solid var(--primary-line);
  border-radius: var(--r-lg);
  overflow: hidden;
}

.closer::after {
  content: '';
  position: absolute;
  right: -8%;
  top: -60%;
  width: 560px;
  height: 560px;
  background: radial-gradient(circle, rgba(255, 139, 114, 0.28), rgba(255, 139, 114, 0) 62%);
  pointer-events: none;
}

.closer__text {
  position: relative;
  z-index: 1;
}

.closer__text h2 {
  margin: 0;
}

.closer__lede {
  margin-top: 8px;
}

.closer__actions {
  position: relative;
  z-index: 1;
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  margin-left: auto;
}

/* ---------- 响应式：统一 980 / 640 ---------- */
@media (max-width: 980px) {
  .hero {
    padding-top: var(--sp-10);
  }

  .hero__in {
    grid-template-columns: 1fr;
    gap: var(--sp-10);
  }

  .stats {
    grid-template-columns: repeat(2, 1fr);
  }

  .stat:nth-child(3) {
    border-left: 0;
    padding-left: 0;
  }

  .stat:nth-child(n + 3) {
    border-top: 1px solid var(--line);
  }

  .companions {
    grid-template-columns: repeat(2, 1fr);
  }

  .steps {
    grid-template-columns: 1fr;
    gap: var(--sp-6);
  }

  .cap {
    grid-template-columns: 40px minmax(0, 1fr);
  }

  .cap__desc,
  .cap__go {
    grid-column: 2;
  }
}

@media (max-width: 640px) {
  .companions {
    grid-template-columns: 1fr;
  }

  .closer {
    padding: var(--sp-8) var(--sp-6);
  }

  .closer__actions {
    margin-left: 0;
  }
}
</style>
