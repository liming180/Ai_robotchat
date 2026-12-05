<template>
  <AppShell footer-note="情绪记录仅你可见">
    <main class="shell">
      <PageHead eyebrow="Mood" title="情绪日历" lede="它不会评价你哪天状态不好，只是把那些日子连起来看。">
        <template #side>
          <BaseButton variant="ghost" size="sm" @click="openLog">记今天</BaseButton>
          <BaseButton variant="ink" size="sm" @click="router.push('/square')">聊聊现在</BaseButton>
        </template>
      </PageHead>

      <div v-if="error" class="form-error" role="alert">
        <AlertCircle :size="14" />
        <span>{{ error }}</span>
      </div>

      <div class="layout">
        <!-- ===== 月历 ===== -->
        <section class="cal" aria-label="情绪月历">
          <div class="cal__head">
            <h2 class="cal__month">{{ monthLabel }} <small>{{ viewYear }}</small></h2>
            <div class="cal__nav">
              <button type="button" class="iconbtn" aria-label="上个月" @click="shiftMonth(-1)"><ChevronLeft :size="15" /></button>
              <button type="button" class="iconbtn" aria-label="下个月" :disabled="isCurrentMonth" @click="shiftMonth(1)"><ChevronRight :size="15" /></button>
            </div>
          </div>

          <div class="cal__legend">
            <span v-for="m in MOODS" :key="m.key" class="lg" :data-mood="m.key"><i class="lg__dot" />{{ m.label }}</span>
          </div>

          <div class="cal__dow">
            <span v-for="d in weekdays" :key="d">{{ d }}</span>
          </div>

          <div v-if="loading && emotionHistory.length === 0" class="cal__grid" aria-busy="true">
            <div v-for="n in 28" :key="n" class="day"><SkeletonBlock :height="12" width="20px" /></div>
          </div>

          <div v-else class="cal__grid">
            <div v-for="(cell, i) in calendarDays" :key="i" class="day--wrap">
              <button
                v-if="cell.day"
                type="button"
                class="day"
                :class="{ 'day--today': cell.isToday, 'day--sel': selectedDate === cell.date }"
                :data-mood="cell.emotion"
                :aria-label="`${cell.date}${cell.emotion ? ' ' + moodLabel(cell.emotion) : ''}`"
                @click="selectedDate = cell.date"
              >
                <span class="day__n">{{ cell.day }}</span>
                <span v-if="cell.emotion" class="day__mood" :data-mood="cell.emotion">
                  <i class="day__dot" />{{ moodLabel(cell.emotion) }}
                </span>
              </button>
              <div v-else class="day day--out" aria-hidden="true" />
            </div>
          </div>
        </section>

        <!-- ===== 右栏 ===== -->
        <aside>
          <div class="panel">
            <h2 class="panel__title">当天详情 <small>{{ selectedLabel }}</small></h2>
            <template v-if="selectedRecord">
              <div class="detail__date">
                <span class="detail__mood" :data-mood="selectedRecord.emotion">{{ moodLabel(selectedRecord.emotion) }}</span>
                <span>强度 {{ selectedRecord.intensity }}</span>
              </div>
              <p class="detail__text">{{ selectedRecord.content || '没有写备注。' }}</p>
            </template>
            <p v-else class="detail__empty">这天还没有记录。<button type="button" class="linkbtn" @click="openLog">现在记一笔 →</button></p>
          </div>

          <div class="panel">
            <h2 class="panel__title">本月分布 <small>{{ monthTotal }} 天</small></h2>
            <div class="dist">
              <div v-for="m in MOODS" :key="m.key" class="dist__row" :data-mood="m.key">
                <span>{{ m.label }}</span>
                <div class="dist__track"><div class="dist__fill" :style="{ width: `${monthDist[m.key].pct}%` }" /></div>
                <span class="dist__n">{{ monthDist[m.key].count }}</span>
              </div>
            </div>
          </div>

          <div class="panel">
            <h2 class="panel__title">这几天</h2>
            <div v-if="recentRecords.length" class="tl">
              <div v-for="r in recentRecords" :key="r.id" class="tl__item" :data-mood="r.emotion">
                {{ moodLabel(r.emotion) }} · 强度 {{ r.intensity }}{{ r.content ? ` — ${r.content}` : '' }}
                <span class="tl__time">{{ shortDate(r.timestamp) }}</span>
              </div>
            </div>
            <p v-else class="detail__empty">还没有记录。</p>
          </div>
        </aside>
      </div>
    </main>

    <!-- ===== 记录心情 ===== -->
    <ModalDialog
      v-model="showLog"
      title="记下今天的心情"
      description="只记给自己看，不会评价好坏。"
      :width="520"
      :close-on-backdrop="!saving"
      :close-on-esc="!saving"
    >
      <p v-if="todayCount > 0" class="today-hint">
        今天已经记过 {{ todayCount }} 次，再保存会新增一条今天的心情。
      </p>

      <div class="mood-picks">
        <button
          v-for="m in MOODS"
          :key="m.key"
          type="button"
          class="mood-pick"
          :data-mood="m.key"
          :aria-pressed="draftEmotion === m.key"
          @click="draftEmotion = m.key"
        >
          {{ m.label }}
        </button>
      </div>

      <label class="field">
        <span>强度 <b>{{ draftIntensity }}</b> / 100</span>
        <input v-model.number="draftIntensity" type="range" min="0" max="100" step="5" class="field__range" aria-label="情绪强度" />
      </label>

      <label class="field">
        <span>一句短标签</span>
        <input v-model="draftNote" type="text" class="field__input" placeholder="例如：下班后去散了步" />
      </label>

      <p v-if="saveError" class="form-error" role="alert">{{ saveError }}</p>

      <template #footer>
        <BaseButton variant="ghost" :disabled="saving" @click="showLog = false">取消</BaseButton>
        <BaseButton variant="ink" :disabled="saving" @click="submitMood">{{ saving ? '保存中…' : '保存心情' }}</BaseButton>
      </template>
      <BaseButton v-if="selectedRecord" variant="quiet" size="sm" :disabled="deleting" @click="deleteOpen = true">删除这条记录</BaseButton>
    </ModalDialog>
    <ModalDialog v-model="deleteOpen" title="删除这条心情记录？" description="删除后无法恢复。" :close-on-backdrop="!deleting" :close-on-esc="!deleting">
      <p>{{ selectedRecord?.content || '没有写备注。' }}</p>
      <p v-if="deleteError" class="form-error" role="alert">{{ deleteError }}</p>
      <template #footer><BaseButton variant="ghost" :disabled="deleting" @click="deleteOpen = false">取消</BaseButton><BaseButton variant="danger" :disabled="deleting" @click="confirmDelete">{{ deleting ? '删除中…' : '确认删除' }}</BaseButton></template>
    </ModalDialog>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { AlertCircle, ChevronLeft, ChevronRight } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import PageHead from '@/components/shell/PageHead.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import { useToast } from '@/composables/useToast'
import { useEmotionStore } from '@/stores/emotion'
import { useEmotionAnalysis } from '@/composables/useEmotionAnalysis'
import type { EmotionType } from '@/types'

const router = useRouter()
const toast = useToast()
const emotionStore = useEmotionStore()
const { emotionHistory, getEmotionCalendarData, getEmotionStats, load, recordEmotion, error } = useEmotionAnalysis()

/** 后端 5 类情绪 → 原型色调；data-mood 走语义 CSS 变量 */
const MOODS: { key: EmotionType; label: string }[] = [
  { key: 'happy', label: '轻快' },
  { key: 'neutral', label: '平静' },
  { key: 'angry', label: '烦躁' },
  { key: 'anxious', label: '疲惫' },
  { key: 'sad', label: '低落' },
]
const moodLabel = (e: EmotionType) => MOODS.find(m => m.key === e)?.label ?? e

const loading = ref(true)
const now = new Date()
const viewYear = ref(now.getFullYear())
const viewMonth = ref(now.getMonth())
const selectedDate = ref(`${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`)

const MONTH_NAMES = ['一月', '二月', '三月', '四月', '五月', '六月', '七月', '八月', '九月', '十月', '十一月', '十二月']
const monthLabel = computed(() => MONTH_NAMES[viewMonth.value])
const isCurrentMonth = computed(() => viewYear.value === now.getFullYear() && viewMonth.value === now.getMonth())

const shiftMonth = (delta: number) => {
  const d = new Date(viewYear.value, viewMonth.value + delta, 1)
  viewYear.value = d.getFullYear()
  viewMonth.value = d.getMonth()
  selectedDate.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`
}

const weekdays = ['一', '二', '三', '四', '五', '六', '日']
const dateKey = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

/** 按日期索引记录；列表按操作倒序（新记录 unshift 置顶），同一天以最新操作为准 */
const recordByDate = computed(() => {
  const map = new Map<string, (typeof emotionHistory.value)[number]>()
  for (const r of emotionHistory.value) {
    const k = dateKey(new Date(r.timestamp))
    if (!map.has(k)) map.set(k, r)
  }
  return map
})

const calendarDays = computed(() => {
  const y = viewYear.value
  const m = viewMonth.value
  const firstDay = new Date(y, m, 1)
  const daysInMonth = new Date(y, m + 1, 0).getDate()
  const startOffset = (firstDay.getDay() + 6) % 7
  const calData = getEmotionCalendarData(y, m)
  type Cell = { day: number; date: string; emotion?: EmotionType; intensity?: number; note?: string; isToday: boolean }
  const cells: Cell[] = []
  for (let day = 1; day <= daysInMonth; day += 1) {
    const date = `${y}-${String(m + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
    const rec = recordByDate.value.get(date)
    // 格子情绪优先取当天最新一条记录，与右栏「当天详情」保持一致
    const emotion = rec?.emotion ?? (calData[date] as EmotionType | undefined)
    cells.push({ day, date, emotion, intensity: rec?.intensity, note: rec?.content?.slice(0, 10), isToday: date === selectedDate.value && day === now.getDate() && isCurrentMonth.value })
  }
  const pad: Cell = { day: 0, date: '', isToday: false }
  const leading = Array.from({ length: startOffset }, () => pad)
  const trailing = Array.from({ length: (7 - ((startOffset + daysInMonth) % 7)) % 7 }, () => pad)
  return [...leading, ...cells, ...trailing]
})

const selectedRecord = computed(() => recordByDate.value.get(selectedDate.value))
const selectedLabel = computed(() => {
  const [y, m, d] = selectedDate.value.split('-')
  return `${Number(m)} 月 ${Number(d)} 日`
})

const monthDist = computed(() => {
  const counts = Object.fromEntries(MOODS.map(m => [m.key, 0])) as Record<EmotionType, number>
  let total = 0
  const calData = getEmotionCalendarData(viewYear.value, viewMonth.value)
  for (const v of Object.values(calData)) {
    if (v && counts[v as EmotionType] !== undefined) {
      counts[v as EmotionType] += 1
      total += 1
    }
  }
  const max = Math.max(1, ...Object.values(counts))
  const pct = Object.fromEntries(MOODS.map(m => [m.key, { count: counts[m.key], pct: Math.round((counts[m.key] / max) * 100) }])) as Record<EmotionType, { count: number; pct: number }>
  return { ...pct, _total: total }
})
const monthTotal = computed(() => (monthDist.value as unknown as { _total: number })._total)

const recentRecords = computed(() => [...emotionHistory.value].sort((a, b) => +new Date(b.timestamp) - +new Date(a.timestamp)).slice(0, 6))

const shortDate = (date: Date) => {
  const d = new Date(date)
  return `${d.getMonth() + 1}-${String(d.getDate()).padStart(2, '0')}`
}

/** 今天已记录次数：用于弹窗提示“今天已记录” */
const todayCount = computed(() => {
  const key = dateKey(new Date())
  return emotionHistory.value.filter(r => dateKey(new Date(r.timestamp)) === key).length
})

/* ---------- 记录 ---------- */
const showLog = ref(false)
const draftEmotion = ref<EmotionType>('neutral')
const draftIntensity = ref(60)
const draftNote = ref('')
const saving = ref(false)
const saveError = ref('')

const openLog = () => {
  saveError.value = ''
  showLog.value = true
}

const submitMood = async () => {
  if (saving.value) return
  saving.value = true
  saveError.value = ''
  try {
    await recordEmotion(draftEmotion.value, draftIntensity.value, draftNote.value.trim())
    draftNote.value = ''
    showLog.value = false
    toast.success('心情已记录')
  } catch (e) {
    saveError.value = `记录失败：${(e as Error).message}`
  } finally {
    saving.value = false
  }
}

const deleteOpen = ref(false)
const deleting = ref(false)
const deleteError = ref('')
const confirmDelete = async () => {
  if (!selectedRecord.value || deleting.value) return
  deleting.value = true; deleteError.value = ''
  try {
    await emotionStore.deleteRecord(selectedRecord.value.id)
    deleteOpen.value = false
    toast.success('心情记录已删除')
  } catch (e) { deleteError.value = `删除失败：${(e as Error).message}` }
  finally { deleting.value = false }
}

onMounted(async () => {
  loading.value = true
  try {
    await load(90)
  } catch {
    /* error 已由 store 暴露 */
  } finally {
    loading.value = false
  }
})

// getEmotionStats 保留给后续扩展；当前页面用月度分布即可
void getEmotionStats
</script>

<style scoped>
.form-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: var(--sp-4);
  padding: 10px 12px;
  border: 1px solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: var(--fs-sm);
}

/* ---------- 语义色：data-mood → CSS 变量 ---------- */
[data-mood='happy'] { --mood: var(--amber); }
[data-mood='neutral'] { --mood: var(--accent); }
[data-mood='angry'] { --mood: var(--primary); }
[data-mood='anxious'] { --mood: var(--violet); }
[data-mood='sad'] { --mood: var(--slate); }

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr);
  gap: var(--sp-8);
  align-items: start;
  padding: var(--sp-6) 0 var(--sp-4);
}

/* ---------- 月历 ---------- */
.cal {
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  box-shadow: var(--shadow-1);
  overflow: hidden;
}

.cal__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-5) var(--sp-6);
  border-bottom: 1px solid var(--line);
}

.cal__month {
  display: flex;
  align-items: baseline;
  gap: var(--sp-3);
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.cal__month small {
  font-family: var(--sans);
  font-size: var(--fs-xs);
  font-weight: 400;
  color: var(--muted-dim);
}

.cal__nav {
  display: flex;
  gap: 4px;
  margin-left: auto;
}

.iconbtn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  color: var(--muted);
  background: var(--bg);
  cursor: pointer;
}

.iconbtn:hover {
  color: var(--text-strong);
  border-color: var(--line-strong);
}

.iconbtn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.cal__legend {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-4);
  padding: var(--sp-3) var(--sp-6);
  border-bottom: 1px solid var(--line-soft);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.lg {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.lg__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--mood);
}

.cal__dow {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
  padding: var(--sp-3) var(--sp-4) 0;
}

.cal__dow span {
  text-align: center;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.08em;
  color: var(--muted-dim);
}

.cal__grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
  padding: var(--sp-3) var(--sp-4) var(--sp-5);
}

.day {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  width: 100%;
  height: 52px;
  padding: 7px 8px;
  border: 0;
  border-radius: var(--r-sm);
  background: rgba(31, 27, 23, 0.022);
  color: var(--muted-dim);
  font: inherit;
  text-align: left;
  overflow: hidden;
  transition: background var(--dur) var(--ease);
}

/* 有记录的格子：浅底 + 左侧情绪色条 */
.day[data-mood] {
  background: color-mix(in srgb, var(--mood) 7%, transparent);
}

.day[data-mood]::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--mood);
}

button.day {
  cursor: pointer;
}

button.day:hover {
  background: var(--bg-hover);
}

button.day[data-mood]:hover {
  background: color-mix(in srgb, var(--mood) 13%, transparent);
}

.day__n {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  line-height: 1.1;
  color: var(--muted-dim);
}

/* 情绪行：色点 + 情绪名，不显示强度与短标签 */
.day__mood {
  display: flex;
  align-items: center;
  gap: 4px;
  max-width: 100%;
  min-width: 0;
  font-size: var(--fs-xs);
  color: var(--mood);
  font-weight: 500;
  line-height: 1.15;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.day__dot {
  flex: 0 0 auto;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--mood);
}

.day__note {
  max-width: 100%;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.day__none {
  display: none;
}

/* 前置/后置占位格：与空格同色，保持 7×6 网格完整、不断层 */
.day--out {
  width: 100%;
  height: 52px;
  border: 0;
  border-radius: var(--r-sm);
  background: rgba(31, 27, 23, 0.022);
}

/* 今天：只把日期数字标红加粗，不描边整格 */
.day--today .day__n {
  color: var(--primary);
  font-weight: 700;
}

/* 选中：浅色底 + 内描边，与今天区分 */
.day--sel {
  box-shadow: inset 0 0 0 1.5px var(--primary);
}

/* ---------- 右栏 ---------- */
.panel {
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  padding: var(--sp-5);
  box-shadow: var(--shadow-1);
}

.panel + .panel {
  margin-top: var(--sp-5);
}

.panel__title {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
  margin: 0 0 var(--sp-4);
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
}

.panel__title small {
  margin-left: auto;
  font-family: var(--sans);
  font-size: var(--fs-xs);
  font-weight: 400;
  color: var(--muted-dim);
}

.dist {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dist__row {
  display: grid;
  grid-template-columns: 52px 1fr 28px;
  align-items: center;
  gap: var(--sp-3);
  font-size: var(--fs-sm);
  color: var(--text);
}

.dist__track {
  height: 6px;
  border-radius: 999px;
  background: var(--bg-sunk);
  overflow: hidden;
}

.dist__fill {
  height: 100%;
  border-radius: 999px;
  background: var(--mood);
  transition: width 260ms var(--ease);
}

.dist__n {
  text-align: right;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.detail__date {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
  margin-bottom: var(--sp-3);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.detail__mood {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: var(--r-pill);
  background: color-mix(in srgb, var(--mood) 12%, transparent);
  color: var(--mood);
  font-size: var(--fs-xs);
  font-weight: 500;
}

.detail__text {
  margin: 0 0 var(--sp-4);
  font-size: var(--fs-sm);
  line-height: 1.72;
  color: var(--text);
}

.detail__empty {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
}

.linkbtn {
  border: 0;
  background: transparent;
  color: var(--primary);
  font: inherit;
  cursor: pointer;
}

.linkbtn:hover {
  text-decoration: underline;
}

.tl {
  display: flex;
  flex-direction: column;
}

.tl__item {
  position: relative;
  padding: 0 0 var(--sp-4) var(--sp-5);
  font-size: var(--fs-sm);
  color: var(--text);
}

.tl__item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 7px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--mood);
}

.tl__item::after {
  content: '';
  position: absolute;
  left: 2.5px;
  top: 17px;
  bottom: 0;
  width: 1px;
  background: var(--line);
}

.tl__item:last-child {
  padding-bottom: 0;
}

.tl__item:last-child::after {
  display: none;
}

.tl__time {
  display: block;
  margin-top: 2px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 记录弹窗 ---------- */
.mood-picks {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: var(--sp-4);
}

.today-hint {
  margin: 0 0 var(--sp-4);
  padding: 8px 10px;
  border-radius: var(--r-sm);
  background: var(--primary-soft);
  color: var(--primary);
  font-size: var(--fs-xs);
  line-height: 1.6;
}

.mood-pick {
  padding: 6px 14px;
  border: 1px solid var(--line);
  border-radius: var(--r-pill);
  font: inherit;
  font-size: var(--fs-sm);
  background: var(--bg);
  color: var(--text);
  cursor: pointer;
}

.mood-pick[aria-pressed='true'] {
  border-color: var(--mood);
  background: color-mix(in srgb, var(--mood) 12%, transparent);
  color: var(--mood);
  font-weight: 600;
}

.field {
  display: block;
  margin-bottom: var(--sp-4);
}

.field > span {
  display: block;
  margin-bottom: 6px;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field > span b {
  color: var(--primary);
  font-variant-numeric: tabular-nums;
}

.field__input {
  width: 100%;
  min-height: 42px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg);
  font: inherit;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field__input:focus {
  outline: none;
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.field__range {
  width: 100%;
  accent-color: var(--primary);
}

/* ---------- 响应式：统一 980 / 640 ---------- */
@media (max-width: 980px) {
  .layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .cal__grid {
    gap: 4px;
    padding: var(--sp-2) var(--sp-3) var(--sp-4);
  }

  .day,
  .day--out {
    height: 46px;
    padding: 5px;
  }

  .day__note {
    display: none;
  }

  .day__mood::before {
    display: none;
  }

  .cal__head,
  .cal__legend {
    padding-left: var(--sp-4);
    padding-right: var(--sp-4);
  }
}
</style>
