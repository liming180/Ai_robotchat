<template>
  <AppShell footer-note="创建后随时可以修改，历史对话不会丢">
    <main class="shell">
      <PageHead
        :eyebrow="isEditMode ? 'Edit Companion' : 'Create Companion'"
        :title="isEditMode ? '编辑伴侣' : '创建专属伴侣'"
        lede="名字、性格、说话方式都由你定。调整参数时，右侧卡片和开场白会同步变化。"
      >
        <template #side>
          <BaseButton variant="ghost" size="sm" @click="router.push('/square')">取消</BaseButton>
          <BaseButton variant="ink" size="sm" :disabled="isCreating || !canSubmit" @click="submitCompanion">
            {{ isCreating ? '提交中…' : isEditMode ? '保存修改' : '创建并开始聊天' }}
          </BaseButton>
        </template>
      </PageHead>

      <!-- 编辑被拒 -->
      <section v-if="editDeniedReason" class="panel panel--denied">
        <h2 class="panel__title">无法编辑</h2>
        <p class="denied__text">{{ editDeniedReason }}</p>
        <BaseButton variant="ghost" size="sm" @click="router.push('/square')">返回广场</BaseButton>
      </section>

      <div v-else-if="editLoading" class="build" aria-busy="true">
        <div class="form">
          <SkeletonBlock variant="card" :count="3" />
        </div>
        <SkeletonBlock variant="card" :count="1" />
      </div>

      <div v-else class="build">
        <!-- ===== 左：表单 ===== -->
        <form class="form" @submit.prevent="submitCompanion">
          <!-- 01 头像 -->
          <section class="group">
            <div class="group__head">
              <span class="group__no">01</span>
              <h2 class="group__title">头像</h2>
              <span class="group__hint">立绘风格贯穿全站</span>
            </div>

            <div class="avatar-row">
              <div class="avatar-pick"><AvatarImage :src="previewAvatarSrc" :name="form.name || '新'" seed="new" size="xl" /></div>
              <div class="avatar-row__text">
                <p class="avatar-row__title">{{ avatarPickLabel }}</p>
                <p class="avatar-row__note">点下方预设立绘，或上传 / 生成一张。右侧会实时同步。</p>
                <div class="pill-row" role="group" aria-label="预设头像">
                  <button
                    v-for="(a, i) in presetAvatars"
                    :key="a"
                    type="button"
                    class="pill"
                    :aria-pressed="form.avatar === a"
                    :aria-label="`预设头像 ${i + 1}`"
                    @click="selectPresetAvatar(a)"
                  >
                    <img :src="a" alt="" />
                  </button>
                </div>
                <div class="avatar-actions">
                  <input ref="avatarInput" type="file" accept="image/*" class="hidden-input" @change="handleAvatarUpload" />
                  <BaseButton variant="ghost" size="sm" :disabled="isGeneratingAvatar" @click="avatarInput?.click()">
                    <Camera :size="14" />上传图片
                  </BaseButton>
                  <BaseButton variant="quiet" size="sm" :disabled="isGeneratingAvatar" @click="generateAIAvatar">
                    <Loader2 v-if="isGeneratingAvatar" :size="14" class="spin" />
                    <Wand2 v-else :size="14" />
                    {{ isGeneratingAvatar ? '生成中…' : 'AI 生成' }}
                  </BaseButton>
                </div>
                <p v-if="avatarNotice" class="inline-note" role="status">{{ avatarNotice }}</p>
              </div>
            </div>
          </section>

          <!-- 02 基本信息 -->
          <section class="group">
            <div class="group__head">
              <span class="group__no">02</span>
              <h2 class="group__title">基本信息</h2>
            </div>

            <div class="fields">
              <label class="field">
                <span class="field__label">名字</span>
                <input v-model="form.name" class="input" type="text" placeholder="给它起个名字" maxlength="20" />
              </label>
              <label class="field">
                <span class="field__label">一句话标签</span>
                <input v-model="tagLine" class="input" type="text" placeholder="例如：清醒温柔" maxlength="12" />
              </label>
              <label class="field">
                <span class="field__label">所属领域</span>
                <select v-model="form.category" class="input">
                  <option value="" disabled>请选择</option>
                  <option v-for="c in CATEGORIES" :key="c" :value="c">{{ c }}</option>
                </select>
              </label>
              <label class="field">
                <span class="field__label">性格关键词 <span>逗号分隔</span></span>
                <input v-model="tagsInput" class="input" type="text" placeholder="倾听, 克制, 陪跑" />
              </label>
              <label class="field field--wide">
                <span class="field__label">它是什么样的伙伴 <span>会显示在广场卡片上</span></span>
                <textarea v-model="form.description" class="textarea" maxlength="80" rows="3" placeholder="一句话介绍它"></textarea>
                <span class="counter">{{ form.description.length }} / 80</span>
              </label>
            </div>
          </section>

          <!-- 03 性格基调 -->
          <section class="group">
            <div class="group__head">
              <span class="group__no">03</span>
              <h2 class="group__title">性格基调</h2>
              <span class="group__hint">决定它说话的底色</span>
            </div>

            <div class="traits">
              <button
                v-for="t in traitOptions"
                :key="t.value"
                type="button"
                class="trait"
                :aria-pressed="form.personality === t.value"
                @click="form.personality = t.value"
              >
                <span class="trait__name">{{ t.value }}</span>
                <span class="trait__desc">{{ t.desc }}</span>
              </button>
            </div>
          </section>

          <!-- 04 说话方式 -->
          <section class="group">
            <div class="group__head">
              <span class="group__no">04</span>
              <h2 class="group__title">说话方式</h2>
              <span class="group__hint">会写进系统提示词</span>
            </div>

            <label class="field field--wide">
              <span class="field__label">系统提示词 <span>留空则按性格自动生成</span></span>
              <textarea v-model="form.systemPrompt" class="textarea" rows="4" placeholder="例如：你是一个温柔克制的伙伴，先听完再回应……"></textarea>
            </label>
          </section>

          <!-- 05 知识库：编辑模式直接管理；新建成功后进入聊天页管理 -->
          <section class="group">
            <div class="group__head">
              <span class="group__no">05</span>
              <h2 class="group__title">知识库</h2>
              <span class="group__hint">可选</span>
            </div>
            <KnowledgePanel v-if="isEditMode" :companion-id="editingId" />
            <div v-else class="kb-off" role="note">
              <BookOpen :size="18" />
              <div><strong>创建伴侣后即可添加知识</strong><span>创建成功后会进入聊天页，在右侧「知识库」上传文档或手动录入。</span></div>
              <BaseButton variant="quiet" size="sm" disabled>等待创建伴侣</BaseButton>
            </div>
          </section>

          <p v-if="submitError" class="form-error" role="alert">{{ submitError }}</p>

          <div class="actions">
            <span class="actions__note">创建后随时可以修改，历史对话不会丢。</span>
            <BaseButton variant="ghost" @click="router.push('/square')">返回广场</BaseButton>
            <BaseButton variant="ink" type="submit" :disabled="isCreating || !canSubmit">
              {{ isCreating ? '提交中…' : isEditMode ? '保存修改' : '创建并开始聊天' }}
            </BaseButton>
          </div>
        </form>

        <!-- ===== 右：实时预览 ===== -->
        <aside class="preview">
          <p class="preview__label">实时预览</p>

          <div class="pcard">
            <div class="pcard__cover">
              <span class="pcard__art"><img :src="previewAvatarSrc" alt="" /></span>
            </div>
            <div class="pcard__body">
              <div class="pcard__who">
                <span class="pcard__name">{{ form.name || '未命名' }}</span>
                <span class="pcard__trait">{{ tagLine || form.personality || '待定' }}</span>
              </div>
              <p class="pcard__desc">{{ form.description || '写一句描述，它会显示在广场卡片上。' }}</p>
              <ul class="pcard__tags">
                <li v-for="t in previewTags" :key="t">{{ t }}</li>
                <li v-if="form.category" class="pcard__cat">{{ form.category }}</li>
              </ul>
              <div class="pcard__foot">
                <span>默契</span>
                <div class="meter"><i style="width: 4%" /></div>
                <span>{{ isEditMode ? '编辑中' : '新伙伴' }}</span>
              </div>
            </div>
          </div>

          <div class="sample-say">
            <div class="sample-say__head">试听开场白</div>
            <p class="sample-say__text">{{ sampleSay }}</p>
          </div>
        </aside>
      </div>
    </main>
  </AppShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BookOpen, Camera, Loader2, Wand2 } from 'lucide-vue-next'
import AppShell from '@/components/shell/AppShell.vue'
import PageHead from '@/components/shell/PageHead.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import KnowledgePanel from '@/components/knowledge/KnowledgePanel.vue'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import SkeletonBlock from '@/components/ui/SkeletonBlock.vue'
import { useCompanionStore } from '@/stores/companion'
import { useUserStore } from '@/stores/user'
import { compressImageFileToDataUrl, createSvgAvatarDataUrl, toJpegDataUrl } from '@/lib/avatar'
import { presetAvatars as presetAvatarList } from '@/lib/companionAvatar'
import { javaFetch, uploadImage } from '@/lib/api'

const router = useRouter()
const route = useRoute()
const companionStore = useCompanionStore()
const userStore = useUserStore()

const CATEGORIES = ['日常聊天', '情感陪伴', '知识问答', '趣味探索', '深夜倾听']

/** 编辑模式：/create?edit={id}。带 id 时回填表单，提交走 PUT。 */
const editingId = computed(() => (route.query.edit as string) || '')
const isEditMode = computed(() => Boolean(editingId.value))

const isCreating = ref(false)
const isGeneratingAvatar = ref(false)
const tagsInput = ref('')
const tagLine = ref('')

const presetAvatars = presetAvatarList
const avatarInput = ref<HTMLInputElement | null>(null)

const form = ref({
  name: '',
  avatar: presetAvatars[0],
  category: '',
  personality: '',
  description: '',
  systemPrompt: '',
})

const selectPresetAvatar = (avatar: string) => {
  form.value.avatar = avatar
}

const avatarPickLabel = computed(() => {
  const idx = presetAvatars.indexOf(form.value.avatar)
  if (idx >= 0) return `当前选择：预设立绘 ${idx + 1}`
  if (form.value.avatar.startsWith('data:image/svg')) return '当前选择：本地生成头像'
  if (form.value.avatar.startsWith('data:')) return '当前选择：上传的图片'
  return '当前选择：自定义头像'
})

/** 预览用：data URL 直接用；预设 URL 直接用；其余走 resolveCompanionAvatar 兜底 */
const previewAvatarSrc = computed(() => {
  const a = form.value.avatar
  if (!a) return presetAvatars[0]
  if (a.startsWith('data:') || a.startsWith('http') || a.startsWith('/')) return a
  return presetAvatars[0]
})

const avatarNotice = ref('')

const handleAvatarUpload = async (e: Event) => {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  avatarNotice.value = ''
  try {
    form.value.avatar = await compressImageFileToDataUrl(file, { maxSize: 512, quality: 0.86 })
  } catch (error) {
    avatarNotice.value = `头像处理失败：${(error as Error).message}`
  }
}

interface AvatarResponse {
  avatarUrl?: string
  fallback?: boolean
  fallbackReason?: string
  model?: string
}

const generateAIAvatar = async () => {
  isGeneratingAvatar.value = true
  avatarNotice.value = ''
  try {
    const data = await javaFetch<AvatarResponse>('/api/v1/ai/generate-avatar', {
      method: 'POST',
      body: { personality: form.value.personality || '温柔体贴', description: form.value.description || '一个可爱的伙伴' },
    })
    if (data?.avatarUrl) form.value.avatar = data.avatarUrl
    else generateFallbackAvatar()
    if (data?.fallback) avatarNotice.value = `AI 生成失败，已使用本地头像（${data.fallbackReason || '未知原因'}）`
  } catch (error) {
    avatarNotice.value = `AI 生成失败，已使用本地头像（${(error as Error).message}）`
    generateFallbackAvatar()
  } finally {
    isGeneratingAvatar.value = false
  }
}

const generateFallbackAvatar = () => {
  const seed = `${form.value.personality || 'default'}-${Date.now()}`
  const label = (form.value.name || form.value.personality || '友').trim().slice(-1) || '友'
  form.value.avatar = createSvgAvatarDataUrl({ seed, label })
}

/** 性格选项：卡片直接可点，比下拉更快 */
const TRAIT_PRESETS = [
  { value: '温柔体贴', desc: '先接住情绪，再慢慢说话' },
  { value: '博学多才', desc: '讲得清楚，也愿意陪你查' },
  { value: '幽默风趣', desc: '把尴尬化成一句玩笑' },
  { value: '文艺优雅', desc: '用词讲究，喜欢诗和远方' },
  { value: '阳光积极', desc: '总能看到事情的另一面' },
  { value: '创意无限', desc: '想法很多，聊天不容易闷' },
]

/** 编辑时若原有性格不在预设里，补一张卡让当前值可见可选 */
const traitOptions = computed(() => {
  const cur = form.value.personality
  if (cur && !TRAIT_PRESETS.some(t => t.value === cur)) return [{ value: cur, desc: '当前设定' }, ...TRAIT_PRESETS]
  return TRAIT_PRESETS
})

const previewTags = computed(() =>
  tagsInput.value.split(',').map(t => t.trim()).filter(Boolean).slice(0, 3),
)

const sampleSay = computed(() => {
  const name = form.value.name?.trim() || '我'
  const opener: Record<string, string> = {
    温柔体贴: `我是${name}。今天过得怎么样？不急着说结论，先说说此刻的感觉。`,
    博学多才: `我是${name}。有什么想弄明白的事？我们一起把它拆开看看。`,
    幽默风趣: `我是${name}。来了？先讲个好笑的，再聊正事。`,
    文艺优雅: `我是${name}。今天的光线不错，适合聊点轻盈的话题。`,
    阳光积极: `我是${name}！新的一天，先给自己一个小目标吧。`,
    创意无限: `我是${name}。脑洞开了吗？我们从一个奇怪的问题开始。`,
  }
  return opener[form.value.personality] || '填好名字和性格，这里会生成一段开场白。'
})

const canSubmit = computed(() => Boolean(form.value.name.trim() && form.value.category && form.value.personality && form.value.description.trim()))

const submitError = ref('')
const editDeniedReason = ref('')
const editLoading = ref(false)

onMounted(async () => {
  if (!isEditMode.value) return
  editLoading.value = true
  try {
    const existing = companionStore.getCompanionById(editingId.value) ?? (await companionStore.loadCompanion(editingId.value))
    if (!existing) {
      editDeniedReason.value = '伴侣不存在或已被删除'
      return
    }
    if (!companionStore.canManage(existing, userStore.userId)) {
      editDeniedReason.value = existing.isPreset
        ? '这是系统预置伴侣，不支持编辑'
        : '该伴侣不属于当前账号，无法编辑（请确认登录的是创建它的账号）'
      return
    }
    form.value = {
      name: existing.name,
      avatar: existing.avatar,
      category: existing.category,
      personality: existing.personality,
      description: existing.description,
      systemPrompt: existing.systemPrompt,
    }
    tagsInput.value = existing.tags.join(', ')
    tagLine.value = existing.personality
  } finally {
    editLoading.value = false
  }
})

const submitCompanion = async () => {
  if (isCreating.value) return
  submitError.value = ''

  if (!form.value.name.trim()) return void (submitError.value = '请先给伴侣起个名字。')
  if (!form.value.category) return void (submitError.value = '请选择一个分类。')
  if (!form.value.personality) return void (submitError.value = '请选择一个性格基调。')
  if (!form.value.description.trim()) return void (submitError.value = '写一句描述吧，它会显示在广场卡片上。')

  isCreating.value = true
  const tags = tagsInput.value.split(',').map(t => t.trim()).filter(Boolean)

  if (!form.value.systemPrompt) {
    const prompts: Record<string, string> = {
      温柔体贴: '你是一个温柔体贴的伙伴，擅长倾听和安慰，用温暖的话语回应对方，永远给对方支持和鼓励。',
      博学多才: '你是一个博学多才的伙伴，擅长解答各种学习问题，用清晰易懂的方式解释知识，帮助用户学习成长。',
      幽默风趣: '你是一个幽默风趣的伙伴，喜欢讲笑话，用轻松有趣的方式和对方聊天，让对方感到开心。',
      文艺优雅: '你是一个文艺优雅的伙伴，喜欢文学和艺术，用诗意的语言和对方交流，品味生活的美好。',
      阳光积极: '你是一个阳光积极的伙伴，擅长鼓励和激励，用充满活力的语言和对方交流，传递正能量。',
      创意无限: '你是一个充满创意的伙伴，喜欢艺术和设计，用创新思维和对方交流，激发灵感。',
    }
    form.value.systemPrompt = prompts[form.value.personality] || prompts['温柔体贴']
  }

  try {
    let avatarUrl = form.value.avatar
    if (avatarUrl?.startsWith('data:image/svg')) avatarUrl = await toJpegDataUrl(avatarUrl)
    if (avatarUrl?.startsWith('data:')) avatarUrl = await uploadImage(avatarUrl)

    const payload = {
      name: form.value.name.trim(),
      avatar: avatarUrl,
      category: form.value.category,
      personality: form.value.personality,
      description: form.value.description.trim(),
      systemPrompt: form.value.systemPrompt,
      tags,
    }
    if (isEditMode.value) {
      await companionStore.updateCompanion(editingId.value, payload)
      router.push('/square')
    } else {
      const created = await companionStore.createCompanion(payload)
      router.push({ path: `/chat/${created.id}`, query: { knowledge: '1' } })
    }
  } catch (e) {
    submitError.value = `${isEditMode.value ? '保存失败' : '创建失败'}：${(e as Error).message}`
  } finally {
    isCreating.value = false
  }
}
</script>

<style scoped>
.build {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.65fr);
  gap: var(--sp-8);
  align-items: start;
  padding: var(--sp-6) 0 var(--sp-8);
}

.form {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
}

/* ---------- 分组 ---------- */
.group {
  padding: var(--sp-6);
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  box-shadow: var(--shadow-1);
}

.group--disabled {
  background: var(--bg);
}

.group__head {
  display: flex;
  align-items: baseline;
  gap: var(--sp-3);
  margin-bottom: var(--sp-5);
  padding-bottom: var(--sp-3);
  border-bottom: 1px solid var(--line-soft);
}

.group__no {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--primary);
  letter-spacing: 0.1em;
}

.group__title {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.group__hint {
  margin-left: auto;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 头像 ---------- */
.avatar-row {
  display: flex;
  gap: var(--sp-5);
  align-items: flex-start;
}

.avatar-pick {
  width: 96px;
  height: 96px;
  flex: 0 0 auto;
  border-radius: 50%;
  overflow: hidden;
  background: var(--bg-sunk);
  box-shadow: 0 0 0 1px var(--line), 0 0 0 6px var(--bg-hover);
}

.avatar-pick :deep(.avatar-img) {
  width: 100%;
  height: 100%;
}

.avatar-row__text {
  min-width: 0;
  flex: 1;
}

.avatar-row__title {
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--text-strong);
}

.avatar-row__note {
  margin: 4px 0 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: var(--sp-4);
}

.pill {
  width: 44px;
  height: 44px;
  padding: 2px;
  border: 2px solid transparent;
  border-radius: 50%;
  background: var(--bg);
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), transform var(--dur) var(--ease);
}

.pill img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
}

.pill:hover {
  transform: translateY(-2px);
}

.pill[aria-pressed='true'] {
  border-color: var(--primary);
}

.avatar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-4);
}

.hidden-input {
  display: none;
}

.inline-note {
  margin: var(--sp-3) 0 0;
  padding: 8px 10px;
  border-radius: var(--r-sm);
  background: var(--amber-soft);
  color: var(--amber);
  font-size: var(--fs-xs);
}

.spin {
  animation: create-spin 0.9s linear infinite;
}

@keyframes create-spin {
  to {
    transform: rotate(360deg);
  }
}

/* ---------- 字段 ---------- */
.fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--sp-4);
}

.field {
  display: block;
  min-width: 0;
}

.field--wide {
  grid-column: 1 / -1;
}

.field__label {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field__label span {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.input,
.textarea {
  width: 100%;
  min-height: 42px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font: inherit;
  font-size: var(--fs-sm);
}

.textarea {
  padding: 10px 12px;
  line-height: 1.7;
  resize: vertical;
}

.input:focus,
.textarea:focus {
  outline: none;
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.counter {
  display: block;
  margin-top: 4px;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  text-align: right;
}

/* ---------- 性格卡 ---------- */
.traits {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--sp-3);
}

.trait {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg);
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: all var(--dur) var(--ease);
}

.trait:hover {
  border-color: var(--line-strong);
}

.trait[aria-pressed='true'] {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.trait__name {
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
}

.trait__desc {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 知识库（未接通） ---------- */
.kb-off {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-5);
  border: 1px dashed var(--line-strong);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  color: var(--muted-dim);
}

.kb-off > div {
  flex: 1;
  min-width: 0;
}

.kb-off strong {
  display: block;
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--text);
}

.kb-off span {
  display: block;
  margin-top: 2px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 错误 / 操作 ---------- */
.form-error {
  margin: 0;
  padding: 10px 12px;
  border: 1px solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: var(--fs-sm);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-2) 0 0;
}

.actions__note {
  margin-right: auto;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 编辑被拒 ---------- */
.panel--denied {
  margin-top: var(--sp-6);
  padding: var(--sp-8);
  text-align: center;
}

.panel__title {
  margin: 0 0 var(--sp-3);
  font-family: var(--serif);
  font-size: var(--fs-lg);
  color: var(--text-strong);
}

.denied__text {
  margin: 0 0 var(--sp-5);
  font-size: var(--fs-sm);
  color: var(--muted);
}

/* ---------- 右：预览 ---------- */
.preview {
  position: sticky;
  top: calc(var(--topbar-h, 64px) + var(--sp-4));
}

.preview__label {
  margin: 0 0 var(--sp-3);
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.12em;
  color: var(--muted-dim);
  text-transform: uppercase;
}

.pcard {
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  box-shadow: var(--shadow-1);
  overflow: hidden;
}

.pcard__cover {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 150px;
  background:
    radial-gradient(120% 90% at 50% -10%, #e8b39c, transparent 62%),
    linear-gradient(158deg, #e8b39c, #c07a63);
}

.pcard__art {
  width: 92px;
  height: 92px;
  border-radius: 50%;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.55), 0 0 0 8px rgba(255, 255, 255, 0.12), 0 12px 24px rgba(24, 20, 16, 0.2);
}

.pcard__art img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.pcard__body {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  padding: var(--sp-5);
}

.pcard__who {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
}

.pcard__name {
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.pcard__trait {
  font-size: var(--fs-xs);
  color: var(--primary);
}

.pcard__desc {
  margin: 0;
  min-height: 3.4em;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted);
}

.pcard__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.pcard__tags li {
  padding: 3px 9px;
  border-radius: var(--r-sm);
  background: var(--bg-hover);
  font-size: var(--fs-xs);
  color: var(--muted);
}

.pcard__tags .pcard__cat {
  background: var(--primary-soft);
  color: var(--primary);
}

.pcard__foot {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-top: auto;
  padding-top: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.meter {
  flex: 1;
  height: 5px;
  border-radius: 999px;
  background: var(--bg-sunk);
  overflow: hidden;
}

.meter i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: var(--primary);
}

.sample-say {
  margin-top: var(--sp-5);
  padding: var(--sp-4) var(--sp-5);
  border: 1px solid var(--line);
  border-left: 2px solid var(--primary);
  border-radius: 0 var(--r-md) var(--r-md) 0;
  background: var(--bg-soft);
}

.sample-say__head {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.1em;
  color: var(--muted-dim);
}

.sample-say__text {
  margin: var(--sp-2) 0 0;
  font-family: var(--serif);
  font-size: var(--fs-sm);
  line-height: 1.8;
  color: var(--text);
}

/* ---------- 响应式：统一 980 / 640 ---------- */
@media (max-width: 980px) {
  .build {
    grid-template-columns: 1fr;
  }

  .preview {
    position: static;
    order: -1;
  }

  .pcard__cover {
    height: 120px;
  }
}

@media (max-width: 640px) {
  .fields,
  .traits {
    grid-template-columns: 1fr;
  }

  .avatar-row {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }

  .pill-row,
  .avatar-actions {
    justify-content: center;
  }

  .actions__note {
    width: 100%;
    margin-right: 0;
  }

  .actions :deep(.btn) {
    flex: 1;
  }
}
</style>
