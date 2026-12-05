<template>
  <AppShell footer-note="对话内容仅你可见">
    <main class="shell me-main">
      <!-- ===== 账号横卡 ===== -->
      <section class="me">
        <button type="button" class="me__avatar" aria-label="更换头像" @click="openEditProfile">
          <AvatarImage :src="userStore.user?.avatar" :name="userStore.user?.name" :seed="userStore.user?.id || 'self'" size="xl" />
          <span class="me__mask"><Camera :size="18" /></span>
        </button>

        <div class="me__text">
          <h1 class="me__name">
            <span>{{ userStore.user?.name || '我的账号' }}</span>
            <span class="me__badge"><Check :size="11" :stroke-width="2.5" />已登录</span>
          </h1>
          <p class="me__meta">
            <span>{{ userStore.user?.email || userStore.user?.name || '账号已登录' }}</span>
            <span v-if="daysJoined">加入 {{ daysJoined }} 天</span>
            <span>对话仅自己可见</span>
          </p>
        </div>

        <div class="me__actions">
          <BaseButton variant="ghost" size="sm" @click="openEditProfile">编辑资料</BaseButton>
          <BaseButton variant="quiet" size="sm" @click="handleLogout">退出登录</BaseButton>
        </div>
      </section>

      <!-- ===== 数字 ===== -->
      <div class="stats">
        <div class="stat">
          <span class="stat__num">{{ userStore.stats?.companionCount ?? companionStore.allCompanions.length }}<small>位</small></span>
          <span class="stat__label">伴侣</span>
        </div>
        <div class="stat">
          <span class="stat__num">{{ userStore.stats?.conversationCount ?? chatStore.conversations.length }}<small>段</small></span>
          <span class="stat__label">会话</span>
        </div>
        <div v-if="memoryStore.totalCount > 0" class="stat">
          <span class="stat__num">{{ memoryStore.totalCount }}<small>条</small></span>
          <span class="stat__label">已归档记忆</span>
        </div>
        <div class="stat">
          <span class="stat__num">{{ userStore.stats?.messageCount ?? totalMessages }}<small>条</small></span>
          <span class="stat__label">累计对话</span>
        </div>
      </div>

      <div class="layout">
        <!-- ===== 左：收藏 + 快捷入口 ===== -->
        <div>
          <div class="sect-head">
            <h2>收藏的伙伴</h2>
            <span class="sect-head__count">{{ favoriteCompanions.length }} 位</span>
            <router-link to="/square">去广场逛逛 →</router-link>
          </div>

          <div v-if="companionStore.loading && companionStore.allCompanions.length === 0" class="favs" aria-busy="true">
            <div v-for="n in 3" :key="n" class="fav">
              <span class="skel-circle" />
              <div class="fav__copy">
                <SkeletonBlock width="96px" :height="16" />
                <SkeletonBlock width="180px" :height="12" />
              </div>
            </div>
          </div>

          <div v-else-if="favoriteCompanions.length" class="favs">
            <router-link v-for="c in favoriteCompanions" :key="c.id" class="fav" :to="`/chat/${c.id}`">
              <span class="fav__art"><AvatarImage :src="resolveCompanionAvatar(c.avatar)" :name="c.name" :seed="c.id" size="sm" /></span>
              <span class="fav__copy">
                <span class="fav__name"><strong>{{ c.name }}</strong><span>{{ c.personality }}</span></span>
                <span class="fav__desc">{{ lastMsgOf(c.id) || c.description }}</span>
              </span>
              <span class="fav__go">继续聊 <span aria-hidden="true">→</span></span>
            </router-link>
          </div>

          <p v-else class="hint hint--pad">还没有收藏的伙伴，去伴侣广场挑一个吧。</p>

          <div class="sect-head sect-head--gap">
            <h2>快捷入口</h2>
            <span class="sect-head__count">随时可去</span>
          </div>

          <div class="settings">
            <router-link class="setting" to="/memory">
              <Brain class="setting__icon" :size="16" />
              记忆管理
              <span class="setting__go">{{ memoryGoLabel }}</span>
            </router-link>
            <router-link class="setting" to="/calendar">
              <CalendarHeart class="setting__icon" :size="16" />
              情绪日历
              <span class="setting__go">→</span>
            </router-link>
            <router-link class="setting" to="/notes">
              <NotebookPen class="setting__icon" :size="16" />
              我的随笔
              <span class="setting__go">{{ notesGoLabel }}</span>
            </router-link>
          </div>
        </div>

        <!-- ===== 右：最近动态 ===== -->
        <aside>
          <div class="sect-head">
            <h2>最近动态</h2>
            <span class="sect-head__count">7 天内</span>
          </div>

          <div v-if="activityStore.error" class="form-error" role="alert">{{ activityStore.error }}</div>
          <div v-if="activityStore.loading" class="feed"><SkeletonBlock :height="64" /></div>
          <div v-else-if="activities.length" class="feed">
            <div v-for="(a, i) in activities" :key="i" class="feed__item">
              <div class="feed__kind">{{ a.kind }}</div>
              <p class="feed__text">{{ a.text }}</p>
              <div class="feed__time">{{ formatActivityTime(a.createdAt) }}</div>
            </div>
          </div>
          <p v-else class="hint hint--pad">还没有动态。聊几句、记一笔心情，这里就会慢慢长出来。</p>
        </aside>
      </div>
    </main>

    <!-- ===== 编辑资料对话框 ===== -->
    <ModalDialog
      v-model="showEditProfile"
      title="编辑个人资料"
      description="昵称与头像会显示在顶栏、侧栏和聊天页。"
      :width="460"
      :close-on-backdrop="!savingProfile"
      :close-on-esc="!savingProfile"
      @close="resetEditForm"
    >
      <div class="edit-avatar">
        <AvatarImage :src="draftAvatar || userStore.user?.avatar" :name="draftName || userStore.user?.name" :seed="userStore.user?.id || 'self'" size="xl" />
        <div class="edit-avatar__actions">
          <input ref="avatarInputRef" type="file" accept="image/*" class="hidden-input" @change="handleAvatarPick" />
          <BaseButton variant="ghost" size="sm" :disabled="uploadingAvatar" @click="avatarInputRef?.click()">
            <ImagePlus :size="15" />
            {{ uploadingAvatar ? '上传中…' : '上传图片' }}
          </BaseButton>
          <BaseButton variant="quiet" size="sm" :disabled="!draftAvatar" @click="draftAvatar = ''">恢复默认</BaseButton>
        </div>
      </div>

      <label class="field">
        <span>昵称</span>
        <input v-model="draftName" class="input" type="text" placeholder="怎么称呼你" maxlength="20" @keydown.enter.prevent="saveProfile" />
        <small>{{ draftName.trim().length }} / 20</small>
      </label>

      <label class="field field--gap">
        <span>邮箱</span>
        <input class="input" type="email" :value="userStore.user?.email || ''" disabled />
        <small>邮箱是登录凭据，暂不支持修改</small>
      </label>

      <p v-if="profileError" class="form-error" role="alert">{{ profileError }}</p>

      <template #footer>
        <BaseButton variant="ghost" :disabled="savingProfile" @click="showEditProfile = false">取消</BaseButton>
        <BaseButton variant="primary" :disabled="!canSaveProfile" @click="saveProfile">{{ savingProfile ? '保存中…' : '保存' }}</BaseButton>
      </template>
    </ModalDialog>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Brain, CalendarHeart, Camera, Check, ImagePlus, NotebookPen } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import { useToast } from '@/composables/useToast'
import { useCompanionStore } from '@/stores/companion'
import { useChatStore } from '@/stores/chat'
import { useMemoryStore } from '@/stores/memory'
import { useNoteStore } from '@/stores/note'
import { useUserStore } from '@/stores/user'
import { uploadImage } from '@/lib/api'
import { resolveCompanionAvatar } from '@/lib/companionAvatar'
import { compressImage } from '@/lib/image'
import { useActivityStore } from '@/stores/activity'

const router = useRouter()
const companionStore = useCompanionStore()
const chatStore = useChatStore()
const memoryStore = useMemoryStore()
const noteStore = useNoteStore()
const userStore = useUserStore()
const activityStore = useActivityStore()
const toast = useToast()

const favoriteCompanions = computed(() => companionStore.favoriteCompanions)

/** 加入天数：仅在后端返回 createdAt 时展示 */
const daysJoined = computed(() => {
  const raw = userStore.user?.createdAt
  if (!raw) return 0
  const t = new Date(raw).getTime()
  if (Number.isNaN(t)) return 0
  return Math.max(1, Math.floor((Date.now() - t) / 86400e3) + 1)
})

const lastMsgOf = (companionId: string) => {
  const convs = chatStore.conversations.filter(c => c.companionId === companionId)
  const latest = convs.sort((a, b) => +new Date(b.updatedAt) - +new Date(a.updatedAt))[0]
  const last = latest?.messages.slice(-1)[0]
  if (!last) return ''
  const t = last.content.slice(0, 34)
  return last.content.length > 34 ? `${t}…` : t
}

const memoryGoLabel = computed(() => (memoryStore.totalCount > 0 ? `${memoryStore.totalCount} 条 →` : '→'))
const notesGoLabel = computed(() => (noteStore.notes.length > 0 ? `${noteStore.notes.length} 篇 →` : '→'))

/** 累计对话：优先使用后端全量聚合；仅统计请求失败时展示已加载部分 */
const totalMessages = computed(() =>
  userStore.stats?.messageCount ?? chatStore.conversations.reduce((sum, c) => sum + c.messages.length, 0),
)

const activities = computed(() => activityStore.items)
const formatActivityTime = (value: string) => {
  const date = new Date(value)
  const diff = Date.now() - date.getTime()
  if (diff >= 0 && diff < 3600000) return diff < 60000 ? '刚刚' : `${Math.floor(diff / 60000)} 分钟前`
  return date.toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false })
}

onMounted(async () => {
  companionStore.loadCompanions().catch(() => {})
  chatStore.loadConversations(undefined, false, 6).catch(() => {})
  // 缓存里没有 createdAt 时向后端补一次用户信息，拿到后「加入 N 天」才会出现
  if (!userStore.user?.createdAt) userStore.fetchMe().catch(() => {})
  memoryStore.loadMemories().catch(() => {})
  noteStore.loadNotes().catch(() => {})
  userStore.fetchStats().catch(() => {})
  activityStore.loadActivities().catch(() => {})
})

// ── 编辑个人资料 ──
const showEditProfile = ref(false)
const avatarInputRef = ref<HTMLInputElement | null>(null)
const draftName = ref('')
const draftAvatar = ref('')
const uploadingAvatar = ref(false)
const savingProfile = ref(false)
const profileError = ref('')

const openEditProfile = () => {
  draftName.value = userStore.user?.name || ''
  draftAvatar.value = userStore.user?.avatar || ''
  profileError.value = ''
  showEditProfile.value = true
}

const resetEditForm = () => {
  if (savingProfile.value) return
  profileError.value = ''
  uploadingAvatar.value = false
}

const canSaveProfile = computed(() => !(savingProfile.value || uploadingAvatar.value) && draftName.value.trim().length > 0)

const handleAvatarPick = async (e: Event) => {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) {
    profileError.value = '请选择图片文件'
    return
  }
  uploadingAvatar.value = true
  profileError.value = ''
  try {
    const dataUrl = await compressImage(file, 512, 0.9)
    draftAvatar.value = await uploadImage(dataUrl)
  } catch (err) {
    profileError.value = `头像上传失败：${(err as Error).message}`
  } finally {
    uploadingAvatar.value = false
  }
}

const saveProfile = async () => {
  if (!canSaveProfile.value) return
  savingProfile.value = true
  profileError.value = ''
  try {
    await userStore.updateProfile({ name: draftName.value.trim(), avatar: draftAvatar.value })
    showEditProfile.value = false
    toast.success('个人资料已更新')
  } catch (err) {
    profileError.value = (err as Error).message || '保存失败，请重试'
  } finally {
    savingProfile.value = false
  }
}

const handleLogout = () => {
  userStore.logout()
  toast.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
.me-main {
  padding-top: var(--sp-10);
}

/* ---------- 账号横卡 ---------- */
.me {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-6);
  margin-top: var(--sp-4);
  padding: var(--sp-6) var(--sp-8);
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  box-shadow: var(--shadow-1);
  overflow: hidden;
}

.me::before {
  content: '';
  position: absolute;
  inset: -60% auto auto -10%;
  width: 460px;
  height: 460px;
  background: radial-gradient(circle, rgba(255, 139, 114, 0.18), transparent 66%);
  pointer-events: none;
}

.me > * {
  position: relative;
  z-index: 1;
}

.me__avatar {
  position: relative;
  width: 88px;
  height: 88px;
  flex: 0 0 auto;
  padding: 0;
  border: 0;
  border-radius: 50%;
  overflow: hidden;
  background: var(--ink);
  color: var(--on-ink);
  cursor: pointer;
  box-shadow: 0 0 0 1px var(--line), 0 0 0 6px var(--bg-hover);
}

.me__mask {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: #fff;
  background: rgba(20, 16, 13, 0.55);
  opacity: 0;
  transition: opacity var(--dur) var(--ease);
}

.me__avatar:hover .me__mask,
.me__avatar:focus-visible .me__mask {
  opacity: 1;
}

.me__text {
  min-width: 0;
  flex: 1 1 320px;
}

.me__name {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.2;
}

.me__badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 10px;
  border-radius: var(--r-pill);
  background: var(--accent-soft);
  font-family: var(--sans);
  font-size: var(--fs-xs);
  font-weight: 400;
  color: var(--accent);
}

.me__meta {
  margin: var(--sp-2) 0 0;
  font-size: var(--fs-sm);
  color: var(--muted);
}

.me__meta span + span::before {
  content: '·';
  margin: 0 8px;
  color: var(--muted-dim);
}

.me__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
}

/* ---------- 数字 ---------- */
.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin: var(--sp-6) 0 0;
  padding: var(--sp-5) 0;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
}

.stat {
  padding: 0 var(--sp-6);
}

.stat + .stat {
  border-left: 1px solid var(--line-soft);
}

.stat__num {
  display: block;
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  line-height: 1.1;
  color: var(--text-strong);
}

.stat__num small {
  margin-left: 3px;
  font-size: var(--fs-sm);
  font-weight: 400;
  color: var(--muted-dim);
}

.stat__label {
  display: block;
  margin-top: 4px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 双栏 ---------- */
.layout {
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
  gap: var(--sp-8);
  align-items: start;
  padding: var(--sp-10) 0 var(--sp-4);
}

.sect-head {
  display: flex;
  align-items: baseline;
  gap: var(--sp-3);
  padding-bottom: var(--sp-3);
  border-bottom: 1px solid var(--line);
}

.sect-head--gap {
  margin-top: var(--sp-8);
}

.sect-head h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.sect-head__count {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.sect-head a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 36px;
  padding: 0 4px;
  margin-left: auto;
  font-size: var(--fs-sm);
  color: var(--muted);
  text-decoration: none;
}

.sect-head a:hover {
  color: var(--primary);
}

/* ---------- 收藏 ---------- */
.favs {
  display: flex;
  flex-direction: column;
  margin-top: var(--sp-2);
}

.fav {
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-4) var(--sp-2);
  border-bottom: 1px solid var(--line-soft);
  color: inherit;
  text-decoration: none;
  transition: background var(--dur) var(--ease);
}

.fav:hover {
  background: var(--bg-soft);
}

.fav__art {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  overflow: hidden;
  background: var(--bg-sunk);
  box-shadow: 0 0 0 1px var(--line);
}

/* 让 AvatarImage 填满容器，避免固定 size 与容器尺寸不一致造成偏移 */
.me__avatar :deep(.avatar-img),
.fav__art :deep(.avatar-img) {
  width: 100%;
  height: 100%;
}

.skel-circle {
  width: 52px;
  height: 52px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: linear-gradient(90deg, var(--bg-hover) 25%, var(--bg-sunk) 50%, var(--bg-hover) 75%);
  background-size: 200% 100%;
  animation: skel 1.4s ease infinite;
}

@keyframes skel {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}

.fav__copy {
  min-width: 0;
}

.fav__name {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
}

.fav__name strong {
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
}

.fav__name span {
  font-size: var(--fs-xs);
  color: var(--primary);
}

.fav__desc {
  display: block;
  margin: 2px 0 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.fav__go {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
  padding: 0 var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  font-size: var(--fs-sm);
  color: var(--text);
  background: var(--bg-soft);
  white-space: nowrap;
}

.fav:hover .fav__go {
  border-color: var(--primary-line);
  color: var(--primary);
}

.hint {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
}

.hint--pad {
  padding: var(--sp-5) 0;
}

/* ---------- 快捷入口 ---------- */
.settings {
  margin-top: var(--sp-6);
}

.setting {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  width: 100%;
  min-height: 52px;
  padding: 0 var(--sp-2);
  border-bottom: 1px solid var(--line-soft);
  font-size: var(--fs-sm);
  color: var(--text);
  text-decoration: none;
}

.setting:last-child {
  border-bottom: 0;
}

.setting__icon {
  color: var(--muted-dim);
  flex: 0 0 auto;
}

.setting__go {
  margin-left: auto;
  color: var(--muted-dim);
  font-size: var(--fs-xs);
}

.setting:hover .setting__go {
  color: var(--primary);
}

/* ---------- 最近动态 ---------- */
.feed {
  display: flex;
  flex-direction: column;
  margin-top: var(--sp-2);
}

.feed__item {
  position: relative;
  padding: 0 0 var(--sp-5) var(--sp-6);
}

.feed__item::before {
  content: '';
  position: absolute;
  left: 3px;
  top: 8px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.feed__item::after {
  content: '';
  position: absolute;
  left: 6px;
  top: 20px;
  bottom: 0;
  width: 1px;
  background: var(--line);
}

.feed__item:last-child {
  padding-bottom: 0;
}

.feed__item:last-child::after {
  display: none;
}

.feed__kind {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.1em;
  color: var(--accent);
}

.feed__text {
  margin: 3px 0 0;
  font-size: var(--fs-sm);
  line-height: 1.65;
  color: var(--text);
}

.feed__time {
  margin: 3px 0 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 编辑资料 ---------- */
.edit-avatar {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  margin-bottom: var(--sp-5);
}

.edit-avatar__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.hidden-input {
  display: none;
}

.field {
  display: block;
  margin-bottom: var(--sp-3);
}

.field > span {
  display: block;
  margin-bottom: 6px;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field small {
  display: block;
  margin-top: 4px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.field--gap {
  margin-top: var(--sp-4);
}

.field .input {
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

.field .input:focus {
  outline: none;
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.field .input:disabled {
  background: var(--bg-hover);
  color: var(--muted-dim);
}

.form-error {
  margin: var(--sp-2) 0 0;
  padding: 8px 10px;
  border: 1px solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: var(--fs-sm);
}

/* ---------- 响应式：统一 980 / 640 ---------- */
@media (max-width: 980px) {
  .layout {
    grid-template-columns: 1fr;
  }

  .stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-5) 0;
  }

  .stat:nth-child(odd) {
    border-left: 0;
  }

  .stat:nth-child(3),
  .stat:nth-child(4) {
    border-top: 1px solid var(--line-soft);
    padding-top: var(--sp-5);
  }
}

@media (max-width: 640px) {
  .me {
    padding: var(--sp-5);
  }

  .me__actions {
    width: 100%;
  }

  .me__actions :deep(.btn) {
    flex: 1;
  }

  .fav {
    grid-template-columns: 44px minmax(0, 1fr);
  }

  .fav__art {
    width: 44px;
    height: 44px;
  }

  .fav__go {
    grid-column: 1 / -1;
    justify-content: center;
  }
}
</style>
