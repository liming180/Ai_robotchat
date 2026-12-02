<template>
  <div class="chat nova" :class="{ 'is-quiet': !panelOpen }">
    <div v-if="railOpen || panelOpen" class="chat-scrim" :class="{ 'is-mobile-only': panelOpen && !railOpen }" @click="closeDrawers" />

    <!-- ===== 左侧会话列表 ===== -->
    <aside class="chat-side" :class="{ 'is-open': railOpen }">
      <div class="rail__head">
        <router-link class="rail-brand" to="/square" aria-label="朝暮">
          <BrandMark size="sm" />
        </router-link>
      </div>

      <!-- 当前伴侣 -->
      <button
        type="button"
        class="rail-companion"
        title="切换伴侣"
        aria-haspopup="dialog"
        :aria-expanded="pickerOpen"
        @click="openCompanionPicker"
      >
        <AvatarImage
          :src="resolveCompanionAvatar(currentCompanion?.avatar)"
          :name="currentCompanion?.name"
          :seed="currentCompanion?.id || 'companion'"
          size="md"
        />
        <span class="rail-companion__text">
          <span class="rail-companion__name">{{ currentCompanion?.name || '伴侣' }}</span>
          <span class="rail-companion__trait">{{ currentCompanion?.personality || '专属伴侣' }}</span>
        </span>
        <ChevronsUpDown :size="14" />
      </button>

      <div class="rail-newline">
        <button type="button" class="rail-newchat" @click="createNewConversation">
          <Plus :size="15" />
          新对话
        </button>
      </div>

      <div class="rail-search">
        <input v-model="railQuery" type="search" placeholder="搜索这段伴侣的对话" aria-label="搜索对话" />
      </div>

      <div class="rail-list">
        <template v-for="group in groupedConversations" :key="group.label">
          <div class="rail-group">{{ group.label }}</div>
          <div
            v-for="conv in group.items"
            :key="conv.id"
            class="conv"
            role="button"
            tabindex="0"
            :aria-current="chatStore.currentConversationId === conv.id && !isDraft"
            @click="selectConversation(conv.id)"
            @keydown.enter="selectConversation(conv.id)"
          >
            <span class="conv__body">
              <span class="conv__top">
                <span class="conv__name">{{ conv.title || '新对话' }}</span>
                <span class="conv__time">{{ railTime(conv.updatedAt) }}</span>
              </span>
              <span class="conv__last">{{ previewOf(conv) }}</span>
            </span>
            <button
              type="button"
              class="conv__del"
              aria-label="删除这段对话"
              @click.stop="confirmDelete(conv)"
            >
              <Trash2 :size="13" />
            </button>
          </div>
        </template>

        <template v-if="isDraft">
          <div class="rail-group">新会话</div>
          <div class="conv is-draft" aria-current="true">
            <span class="conv__body">
              <span class="conv__top">
                <span class="conv__name">新对话</span>
                <span class="conv__time">未保存</span>
              </span>
              <span class="conv__last">发出第一条消息后自动创建</span>
            </span>
          </div>
        </template>

        <p v-if="!groupedConversations.length && !isDraft" class="rail-empty">
          {{ railQuery.trim() ? '没有匹配的对话' : '还没有对话，点上面的「新对话」开始' }}
        </p>
      </div>

      <nav class="rail-nav">
        <RouterLink to="/square">广场</RouterLink>
        <RouterLink to="/memory">记忆</RouterLink>
        <RouterLink to="/notes">随笔</RouterLink>
      </nav>

      <div class="rail-me">
        <AvatarImage
          :src="userStore.user?.avatar"
          :name="userStore.user?.name"
          :seed="userStore.user?.id || 'self'"
          size="sm"
        />
        <div class="rail-me__text">
          <div class="rail-me__name">{{ userStore.user?.name || '我' }}</div>
          <div class="rail-me__sub">{{ companionConversations.length }} 段对话</div>
        </div>
        <button type="button" class="icon-btn" aria-label="我的空间" @click="router.push('/profile')">
          <Settings2 :size="15" />
        </button>
      </div>
    </aside>

    <!-- ===== 主区 ===== -->
    <main class="chat-main">
      <!-- 顶栏 -->
      <header class="chat-head">
        <button type="button" class="icon-btn chat-head__burger" aria-label="会话列表" @click="railOpen = true">
          <Menu :size="18" />
        </button>

        <div class="chat-peer">
          <AvatarImage
            :src="resolveCompanionAvatar(currentCompanion?.avatar)"
            :name="currentCompanion?.name"
            :seed="currentCompanion?.id || 'companion'"
            size="md"
          />
          <div class="chat-peer__copy">
            <p class="chat-peer__name">
              {{ currentCompanion?.name || '伴侣' }}
              <span v-if="currentCompanion?.personality" class="chat-peer__tag">
                {{ currentCompanion.personality }}
              </span>
            </p>
            <p class="chat-peer__meta">
              <span class="chat-peer__dot" aria-hidden="true" />
              在线
            </p>
          </div>
        </div>

        <div class="chat-head__right">
          <button
            type="button"
            class="icon-btn"
            title="搜索这段对话"
            aria-label="搜索这段对话"
            :aria-pressed="searchOpen"
            @click="toggleSearch"
          >
            <Search :size="17" />
          </button>

          <button
            type="button"
            class="icon-btn"
            title="编辑伴侣人设"
            aria-label="编辑伴侣人设"
            @click="router.push({ path: '/create', query: { edit: currentCompanion?.id } })"
          >
            <SlidersHorizontal :size="17" />
          </button>

          <button
            type="button"
            class="icon-btn"
            title="随笔笔记"
            aria-label="随笔笔记"
            @click="router.push('/notes')"
          >
            <NotebookPen :size="17" />
          </button>

          <button
            type="button"
            class="icon-btn"
            :title="panelOpen ? '收起关系面板' : '展开关系面板'"
            :aria-label="panelOpen ? '收起关系面板' : '展开关系面板'"
            :aria-pressed="panelOpen"
            @click="panelOpen = !panelOpen"
          >
            <PanelRight :size="17" />
          </button>
        </div>

        <label v-if="searchOpen" class="chat-search">
          <Search :size="13" />
          <input
            ref="searchInputRef"
            v-model="searchQuery"
            type="search"
            placeholder="在这段对话里找"
            aria-label="搜索消息内容"
          />
          <span>{{ searchHint }}</span>
          <button type="button" class="chat-search__close" aria-label="关闭搜索" @click="closeSearch">
            <X :size="13" />
          </button>
        </label>
      </header>

      <!-- 消息流 -->
      <div ref="messagesContainer" class="chat-stream" @scroll="onStreamScroll">
        <div class="chat-stream__inner">
          <!-- 落库/上传等非致命提示 -->
          <div v-if="dataWarning || chatStore.error" class="chat-warn" role="alert">
            <AlertCircle :size="14" />
            {{ dataWarning || chatStore.error }}
          </div>

          <!-- 欢迎屏 / 空会话 -->
          <div v-if="!chatStore.currentMessages.length && !isTyping" class="chat-welcome">
            <AvatarImage
              :src="resolveCompanionAvatar(currentCompanion?.avatar)"
              :name="currentCompanion?.name"
              :seed="currentCompanion?.id || 'companion'"
              size="xl"
            />
            <h2>Hi，我是 {{ currentCompanion?.name || '你的伴侣' }}</h2>
            <p>{{ currentCompanion?.description || '很高兴认识你，有什么想聊的吗？' }}</p>

            <div class="chat-welcome__suggests">
              <button
                v-for="s in dynamicSuggestions"
                :key="s"
                type="button"
                class="chip"
                @click="useQuickReply(s)"
              >
                {{ s }}
              </button>
            </div>
          </div>

          <!-- 日期分隔 -->
          <div v-if="chatStore.currentMessages.length" class="daymark">{{ daymarkText }}</div>

          <!-- 消息 -->
          <TransitionGroup name="msg" tag="div" class="chat-msgs">
            <div
              v-for="(message, index) in chatStore.currentMessages"
              :key="message.id"
              class="msg"
              :class="[
                message.role === 'user' ? 'msg--me' : 'msg--ai',
                isGroupStart(index) ? 'msg--start' : '',
                isSearchHit(message) ? 'is-hit' : '',
              ]"
            >
              <AvatarImage
                v-if="message.role === 'assistant'"
                class="msg__avatar"
                :src="resolveCompanionAvatar(currentCompanion?.avatar)"
                :name="currentCompanion?.name"
                :seed="currentCompanion?.id || 'companion'"
                size="sm"
              />

              <div class="msg__body">
                <p v-if="isGroupStart(index)" class="msg__meta">
                  <span class="msg__who">{{ message.role === 'user' ? '我' : (currentCompanion?.name || '伴侣') }}</span>
                  <span>{{ formatClock(message.timestamp) }}</span>
                </p>

                <div class="msg__line">
                  <div class="msg__text">
                    <!-- 图片附件 -->
                    <div v-if="message.images?.length" class="msg__images">
                      <button
                        v-for="(img, idx) in message.images"
                        :key="idx"
                        type="button"
                        class="msg__image"
                        @click="openImagePreview(img)"
                      >
                        <img :src="img" alt="消息图片" />
                      </button>
                    </div>

                    <!-- 正文：最后一条 AI 消息用打字机，历史消息直出 -->
                    <TypewriterText
                      v-if="message.role === 'assistant' && message.content"
                      :text="message.content"
                      :enabled="isLastMessage(index) && shouldTypeLast"
                      :max-duration="1600"
                      @done="onTyped"
                    />
                    <p v-else-if="message.content" class="msg__plain">{{ message.content }}</p>
                  </div>

                  <!-- AI 消息操作 -->
                  <button
                    v-if="message.role === 'assistant' && message.content"
                    type="button"
                    class="msg__more"
                    :aria-expanded="openMenuId === message.id"
                    aria-label="消息操作"
                    @click.stop="toggleMessageMenu(message, $event)"
                  >
                    <MoreHorizontal :size="14" />
                  </button>
                </div>

                <div
                  v-if="openMenuId === message.id"
                  class="msg__menu"
                  :class="{ 'is-up': menuUpId === message.id }"
                >
                  <button type="button" @click="copyMessage(message.content); openMenuId = ''">
                    <Copy :size="13" /> 复制
                  </button>
                  <button
                    type="button"
                    :disabled="savingNoteId === message.id"
                    @click="saveMessageAsNote(message); openMenuId = ''"
                  >
                    <NotebookPen :size="13" />
                    {{ savingNoteId === message.id ? '保存中…' : '存为笔记' }}
                  </button>
                </div>
              </div>
            </div>
          </TransitionGroup>

          <!-- 流式输出 / 等待 -->
          <div v-if="isTyping" class="msg msg--ai msg--start">
            <AvatarImage
              class="msg__avatar"
              :src="resolveCompanionAvatar(currentCompanion?.avatar)"
              :name="currentCompanion?.name"
              :seed="currentCompanion?.id || 'companion'"
              size="sm"
            />
            <div class="msg__body">
              <p class="msg__meta">
                <span class="msg__who">{{ currentCompanion?.name || '伴侣' }}</span>
                <span>正在输入</span>
              </p>
              <div class="msg__text">
                <p v-if="streamingContent" class="msg__plain">
                  {{ streamingContent }}
                  <StreamingCursor />
                </p>
                <StreamingCursor v-else dots text="正在想" />
              </div>
            </div>
          </div>
        </div>

        <button v-if="showJumpLatest" type="button" class="jump-latest" @click="jumpToLatest">
          {{ pendingNewCount > 0 ? `${pendingNewCount} 条新消息` : '回到最新' }}
        </button>
      </div>

      <!-- 输入区 -->
      <div class="chat-composer">
        <div class="chat-composer__inner">
          <!-- 待发送图片 -->
          <div v-if="pendingImages.length" class="composer-images">
            <div v-for="(img, idx) in pendingImages" :key="idx" class="composer-image">
              <img :src="img" alt="待发送图片" />
              <button
                type="button"
                class="composer-image__del"
                aria-label="移除这张图片"
                @click="removeImage(idx)"
              >
                <X :size="11" />
              </button>
            </div>
          </div>

          <div class="composer-shell" :class="{ 'is-focused': inputFocused }">
            <textarea
              ref="textareaRef"
              v-model="messageInput"
              rows="1"
              :placeholder="`和 ${currentCompanion?.name ?? 'TA'} 说点什么`"
              class="composer-input"
              aria-label="消息输入框"
              @keydown.enter.exact.prevent="sendMessage"
              @keydown.enter.shift.exact="() => {}"
              @input="autoResize"
              @focus="inputFocused = true"
              @blur="inputFocused = false"
              @paste="handlePaste"
            />

            <div class="composer-bar">
              <button
                type="button"
                class="composer-ico"
                title="上传图片"
                aria-label="上传图片"
                :disabled="isTyping"
                @click="fileInputRef?.click()"
              >
                <ImagePlus :size="17" />
              </button>
              <input
                ref="fileInputRef"
                type="file"
                accept="image/*"
                multiple
                class="hidden-input"
                @change="handleFileSelect"
              />

              <button
                type="button"
                class="distill-toggle"
                disabled
                title="知识库管理尚未接通"
              >
                <Archive :size="12" />
                <span>沉淀对话</span>
              </button>

              <span class="composer-hint"><kbd>Enter</kbd> 发送 · <kbd>Shift</kbd>+<kbd>Enter</kbd> 换行</span>

              <button
                type="button"
                class="composer-send"
                :disabled="(!messageInput.trim() && !pendingImages.length) || isTyping"
                @click="sendMessage"
              >
                发送
                <Send :size="13" />
              </button>
            </div>
          </div>

          <div class="composer-foot">
            <label class="composer-rag">
              <ToggleSwitch v-model="enableRAG" size="sm" label="知识库增强" />
              知识库增强（RAG）
            </label>
            <span class="composer-hint composer-hint--foot">可粘贴图片</span>
          </div>
        </div>
      </div>
    </main>

    <!-- ===== 右侧关系面板 ===== -->
    <aside class="panel" :class="{ 'is-open': panelOpen }">
      <!-- 收起态 -->
      <div class="panel__strip">
        <div class="panel__mini-ring">
          <ProgressRing :value="currentCompanion?.intimacy ?? 0" :size="46" :stroke="4" />
          <b>{{ currentCompanion?.intimacy ?? 0 }}</b>
        </div>
        <button type="button" class="icon-btn" aria-label="记忆" title="记忆" @click="openPanel('memory')">
          <Plus :size="17" />
        </button>
        <button type="button" class="icon-btn" aria-label="轨迹" title="轨迹" @click="openPanel('trail')">
          <Activity :size="17" />
        </button>
        <button type="button" class="icon-btn" aria-label="档案" title="档案" @click="openPanel('file')">
          <FileText :size="17" />
        </button>
        <button type="button" class="icon-btn" aria-label="知识库" title="知识库" @click="openPanel('knowledge')">
          <BookOpen :size="17" />
        </button>
      </div>

      <!-- 展开态 -->
      <div class="panel__full">
        <div class="panel__head">
          <AvatarImage
            :src="resolveCompanionAvatar(currentCompanion?.avatar)"
            :name="currentCompanion?.name"
            :seed="currentCompanion?.id || 'companion'"
            size="sm"
          />
          <div class="panel__head-text">
            <div class="panel__name">{{ currentCompanion?.name || '伴侣' }}</div>
            <div class="panel__meta">已记住 {{ memoryStore.totalCount }} 条</div>
          </div>
          <button type="button" class="icon-btn" aria-label="收起面板" @click="panelOpen = false">
            <ChevronRight :size="14" />
          </button>
        </div>

        <div class="panel__bond">
          <ProgressRing :value="bond" :size="126" :stroke="8" />
          <div class="panel__bond-text">
            <div class="panel__bond-num">{{ bond }}<span>%</span></div>
            <p>聊了 {{ daysChatted }} 天</p>
          </div>
        </div>

        <div class="panel__tabs" role="tablist">
          <button
            v-for="t in tabs"
            :key="t.id"
            type="button"
            role="tab"
            :aria-selected="activeTab === t.id"
            @click="activeTab = t.id"
          >
            {{ t.label }}
          </button>
        </div>

        <div class="panel__body">
          <!-- 记忆 -->
          <template v-if="activeTab === 'memory'">
            <p class="panel__scope">{{ panelMemoryScope }}</p>
            <div v-if="panelMemories.length" class="panel__mems">
              <div v-for="m in panelMemories" :key="m.id" class="panel__mem">
                <span class="panel__mem-kind">{{ memoryKindLabel(m.type) }}</span>
                <p class="panel__mem-text">{{ m.content }}</p>
              </div>
            </div>
            <p class="panel__empty">还没有记忆。聊几句，它就记住了。</p>
            <RouterLink to="/memory" class="panel__more">查看全部 {{ memoryStore.totalCount }} 条记忆</RouterLink>
          </template>

          <!-- 轨迹 -->
          <template v-else-if="activeTab === 'trail'">
            <p class="panel__scope">全局统计</p>
            <div class="panel__stats">
              <div class="panel__stat"><b>{{ trailStats.weekly }}</b><span>本周消息</span></div>
              <div class="panel__stat"><b>{{ daysChatted }}</b><span>相处天数</span></div>
              <div class="panel__stat"><b>{{ companionConversations.length }}</b><span>会话数</span></div>
              <div class="panel__stat"><b>{{ trailStats.total }}</b><span>累计消息</span></div>
            </div>
            <p class="panel__label">最近 7 天心情</p>
            <div class="panel__moods">
              <div
                v-for="d in moodStrip"
                :key="d.key"
                class="panel__mood"
                :data-mood="d.mood || ''"
                :title="d.title"
              >
                <i />
                <span>{{ d.day }}</span>
              </div>
            </div>
            <RouterLink to="/calendar" class="panel__more">打开情绪日历</RouterLink>
          </template>

          <!-- 档案 -->
          <template v-else>
            <p class="panel__label">性格描述</p>
            <p class="panel__text">
              {{ currentCompanion?.personality || '还没有写性格描述。' }}
            </p>
            <p class="panel__label">所属分类</p>
            <span class="panel__chip">{{ currentCompanion?.category || '日常聊天' }}</span>
            <p class="panel__label">关键词</p>
            <div class="panel__tags">
              <span v-for="t in (currentCompanion?.tags || [])" :key="t" class="panel__chip">{{ t }}</span>
              <span v-if="!currentCompanion?.tags?.length" class="panel__text">没有标签。</span>
            </div>
            <RouterLink to="/create" class="panel__more">在伴侣工坊里调整</RouterLink>
          </template>

          <!-- 知识库（尚未接通）：与上方 v-if 链互斥，独立 v-if -->
          <template v-if="activeTab === 'knowledge'">
            <p class="panel__label">知识库</p>
            <p class="panel__text">知识库管理尚未接通</p>
            <p class="panel__text panel__text--dim">后端接口完成后，这里可以挂多份文档让 {{ currentCompanion?.name || '伴侣' }} 学习。</p>
            <button type="button" class="panel__more panel__more--btn" disabled>新建知识库</button>
          </template>
        </div>
      </div>
    </aside>

    <!-- ===== 删除会话确认 ===== -->
    <ModalDialog
      :model-value="deleteTarget !== null"
      :title="deleteTarget ? `删除「${deleteTarget.title || '新对话'}」？` : '删除这段对话？'"
      :description="deleteTarget?.messages[0]?.content ? `最后一句：${deleteTarget.messages[0].content.trim().slice(0, 20)}${deleteTarget.messages[0].content.trim().length > 20 ? '…' : ''}` : ''"
      :width="440"
      :close-on-backdrop="!deletingConv"
      :close-on-esc="!deletingConv"
      initial-focus="footer-first"
      @close="closeDeleteDialog"
    >
      <p class="panel__text">删掉之后无法恢复，这段对话里的内容也不会再出现在记忆提取里。</p>
      <p v-if="deleteConvError" class="form-error" role="alert">{{ deleteConvError }}</p>
      <template #footer>
        <BaseButton variant="ghost" :disabled="deletingConv" @click="closeDeleteDialog">取消</BaseButton>
        <BaseButton variant="danger" :disabled="deletingConv" @click="doDeleteConversation">
          {{ deletingConv ? '删除中…' : '删除' }}
        </BaseButton>
      </template>
    </ModalDialog>

    <!-- 伴侣选择器：切换伴侣（跳转对应对话）/ 新建伴侣 -->
    <Transition name="fade">
      <div
        v-if="pickerOpen"
        class="picker-layer"
        @click.self="pickerOpen = false"
        @keydown.esc="pickerOpen = false"
      >
        <div
          ref="pickerCard"
          class="picker-card"
          role="dialog"
          aria-modal="true"
          aria-labelledby="picker-title"
          tabindex="-1"
        >
          <header class="picker-head">
            <h2 id="picker-title">选择一位伴侣开始对话</h2>
            <button type="button" class="icon-btn" aria-label="关闭" @click="pickerOpen = false">
              <X :size="16" />
            </button>
          </header>

          <div class="picker-body">
            <p v-if="companionStore.loading && !companionStore.allCompanions.length" class="picker-hint">
              正在加载伴侣…
            </p>
            <p v-else-if="!companionStore.allCompanions.length" class="picker-hint">
              还没有伴侣，先创建一个吧。
            </p>
            <div v-else class="picker-grid">
              <button
                v-for="c in companionStore.allCompanions"
                :key="c.id"
                type="button"
                class="picker-item"
                :class="{ 'is-active': c.id === companionId }"
                @click="pickCompanion(c.id)"
              >
                <AvatarImage
                  :src="resolveCompanionAvatar(c.avatar)"
                  :name="c.name"
                  :seed="c.id"
                  size="lg"
                />
                <span class="picker-item__text">
                  <span class="picker-item__name">{{ c.name }}</span>
                  <span class="picker-item__trait">
                    {{ c.personality || c.description || '专属伴侣' }}
                  </span>
                </span>
              </button>
            </div>
          </div>

          <footer class="picker-foot">
            <button type="button" class="picker-create" @click="goCreateCompanion">
              <Plus :size="14" />
              创建新伴侣
            </button>
          </footer>
        </div>
      </div>
    </Transition>

    <!-- 图片全屏预览 -->
    <Transition name="fade">
      <div v-if="previewImage" class="img-preview" @click="previewImage = null">
        <img :src="previewImage" alt="预览图片" />
      </div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useCompanionStore } from '@/stores/companion'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'
import { useNoteStore } from '@/stores/note'
import { useMemoryStore } from '@/stores/memory'
import { useEmotionStore } from '@/stores/emotion'
import { uploadImage } from '@/lib/api'
import { describeChatError } from '@/lib/chatError'
import { compressImage } from '@/lib/image'
import { resolveCompanionAvatar } from '@/lib/companionAvatar'
import { useStreamingChat } from '@/composables/useStreamingChat'
import {
  Activity,
  AlertCircle,
  Archive,
  BookOpen,
  ChevronRight,
  ChevronsUpDown,
  Copy,
  FileText,
  ImagePlus,
  Menu,
  MoreHorizontal,
  NotebookPen,
  PanelRight,
  Plus,
  Search,
  Send,
  Settings2,
  SlidersHorizontal,
  Trash2,
  X,
} from 'lucide-vue-next'
import ProgressRing from '@/components/ui/ProgressRing.vue'
import ModalDialog from '@/components/ui/ModalDialog.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import StreamingCursor from '@/components/ui/StreamingCursor.vue'
import TypewriterText from '@/components/ui/TypewriterText.vue'
import ToggleSwitch from '@/components/ui/ToggleSwitch.vue'
import AvatarImage from '@/components/ui/AvatarImage.vue'
import BrandMark from '@/components/nova/BrandMark.vue'
import { useToast } from '@/composables/useToast'
import type { Conversation, Message } from '@/types'

const route = useRoute()
const router = useRouter()
const companionStore = useCompanionStore()
const chatStore = useChatStore()
const userStore = useUserStore()
const noteStore = useNoteStore()
const memoryStore = useMemoryStore()
const emotionStore = useEmotionStore()

const messageInput = ref('')
const isTyping = ref(false)
const inputFocused = ref(false)
const textareaRef = ref<HTMLTextAreaElement>()
const messagesContainer = ref<HTMLElement>()
const fileInputRef = ref<HTMLInputElement>()
const pendingImages = ref<string[]>([])
const previewImage = ref<string | null>(null)

const enableRAG = ref(true)
const toast = useToast()

/* ---------- 左栏 ---------- */
const railQuery = ref('')
const railOpen = ref(false)

/** 伴侣选择器：图一卡片点击后弹出，可跳转已有伴侣对话或新建伴侣 */
const pickerOpen = ref(false)
const pickerCard = ref<HTMLElement | null>(null)

const openCompanionPicker = async () => {
  pickerOpen.value = true
  // 移动端抽屉开着时先收起，避免抽屉压在弹层下面
  railOpen.value = false
  // 列表可能已过期（在别处新建过伴侣），打开时静默刷新一次
  companionStore.loadCompanions().catch(() => undefined)
  await nextTick()
  pickerCard.value?.focus()
}

/** 选中伴侣：路由切到 /chat/:id，由现有 watch 换掉会话列表 */
const pickCompanion = async (id: string) => {
  pickerOpen.value = false
  railOpen.value = false
  if (id === companionId.value) return
  await router.push(`/chat/${id}`)
}

const goCreateCompanion = () => {
  pickerOpen.value = false
  router.push('/create')
}

/* ---------- 右栏 ---------- */
const panelOpen = ref(false)
const activeTab = ref<'memory' | 'trail' | 'file' | 'knowledge'>('memory')
const tabs = [
  { id: 'memory' as const, label: '记忆' },
  { id: 'trail' as const, label: '轨迹' },
  { id: 'file' as const, label: '档案' },
  { id: 'knowledge' as const, label: '知识库' },
]

const openPanel = (tab: typeof activeTab.value) => {
  activeTab.value = tab
  panelOpen.value = true
}

/* ---------- 消息内搜索 ---------- */
const searchOpen = ref(false)
const searchQuery = ref('')
const searchInputRef = ref<HTMLInputElement>()

/* ---------- 消息操作菜单 ---------- */
const openMenuId = ref('')
/** 靠近视口底部时向上展开，避免菜单被裁在滚动区外 */
const menuUpId = ref('')

/**
 * 切换消息菜单。
 * 先按消息在滚动区内的位置做碰撞判断：下方放不下就改成向上展开。
 */
const toggleMessageMenu = (message: Message, event: MouseEvent) => {
  if (openMenuId.value === message.id) {
    openMenuId.value = ''
    return
  }
  const trigger = event.currentTarget as HTMLElement | null
  const stream = messagesContainer.value
  menuUpId.value = ''
  if (trigger && stream) {
    const rect = trigger.getBoundingClientRect()
    const box = stream.getBoundingClientRect()
    // 菜单最小高度约 88px，加上间距留 12px 余量
    const MENU_SPACE = 96
    menuUpId.value = box.bottom - rect.bottom < MENU_SPACE ? message.id : ''
  }
  openMenuId.value = message.id
}

/* ---------- 回到最新 ---------- */
const showJumpLatest = ref(false)
const pendingNewCount = ref(0)

/**
 * 最后一条 AI 消息是否用打字机。
 * 只在「刚流式结束的那一条」为真，历史消息直出，避免进页面时整屏都在打字。
 */
const shouldTypeLast = ref(false)

const isLastMessage = (index: number) => index === chatStore.currentMessages.length - 1

const onTyped = () => {
  shouldTypeLast.value = false
}

const { streamingContent, isStreaming, sendStreaming, fetchSuggestions, reset: resetStream } = useStreamingChat()

const companionId = computed(() => route.params.id as string)
const currentCompanion = computed(() => companionStore.getCompanionById(companionId.value))
const companionConversations = computed(() => chatStore.getConversationsByCompanion(companionId.value))

/** 草稿态：当前没有选中任何会话 */
const isDraft = computed(() => !chatStore.currentConversationId)

const DEFAULT_SUGGESTIONS = ['你好呀 👋', '今天过得怎么样？', '给我讲个笑话 😄', '陪我聊聊天']
const dynamicSuggestions = ref<string[]>([...DEFAULT_SUGGESTIONS])

/* ---------- 左栏：预览、时间、分组 ---------- */

/** 会话最后一句预览；还没有消息时给占位 */
const previewOf = (conv: Conversation) => {
  const last = conv.messages[conv.messages.length - 1]
  if (!last) return '还没有消息'
  return last.content?.trim() || (last.images?.length ? '[图片]' : '还没有消息')
}

/** 今天显示 HH:mm，昨天显示「昨天」，更早显示 M/D */
const railTime = (date: Date) => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const day = new Date(date)
  day.setHours(0, 0, 0, 0)
  const diffDays = Math.round((today.getTime() - day.getTime()) / 864e5)
  if (diffDays === 0) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false })
  }
  if (diffDays === 1) return '昨天'
  return `${date.getMonth() + 1}/${date.getDate()}`
}

const filteredConversations = computed(() => {
  const q = railQuery.value.trim().toLowerCase()
  if (!q) return companionConversations.value
  return companionConversations.value.filter(
    c => (c.title || '').toLowerCase().includes(q) || previewOf(c).toLowerCase().includes(q),
  )
})

const groupedConversations = computed(() => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const buckets: Record<string, Conversation[]> = { 今天: [], 昨天: [], 更早: [] }
  for (const c of filteredConversations.value) {
    const d = new Date(c.updatedAt)
    d.setHours(0, 0, 0, 0)
    const diffDays = Math.round((today.getTime() - d.getTime()) / 864e5)
    if (diffDays <= 0) buckets['今天'].push(c)
    else if (diffDays === 1) buckets['昨天'].push(c)
    else buckets['更早'].push(c)
  }
  return Object.entries(buckets)
    .filter(([, items]) => items.length)
    .map(([label, items]) => ({ label, items }))
})

/* ---------- 右栏数据 ---------- */

const bond = computed(() => currentCompanion.value?.intimacy ?? 0)

const daysChatted = computed(() => {
  const created = currentCompanion.value?.createdAt
  if (!created) return 1
  return Math.max(1, Math.ceil((Date.now() - new Date(created).getTime()) / 864e5))
})

/** 记忆优先取当前伴侣名下的；后端未带 companionId 时回退全局并标注 */
const companionMemories = computed(() => memoryStore.memoriesOf(companionId.value))
const panelMemories = computed(() =>
  companionMemories.value.length ? companionMemories.value.slice(0, 5) : memoryStore.memories.slice(0, 5),
)
const panelMemoryScope = computed(() =>
  companionMemories.value.length ? `关于你，${currentCompanion.value?.name ?? 'TA'}记下的` : '关于你，不限伴侣',
)

const MEMORY_KIND_LABEL: Record<string, string> = {
  preference: '偏好',
  habit: '习惯',
  important_date: '日子',
  milestone: '里程碑',
}
const memoryKindLabel = (type: string) => MEMORY_KIND_LABEL[type] || type

const trailStats = computed(() => {
  const list = chatStore.currentMessages
  const now = Date.now()
  const weekly = list.filter(m => now - new Date(m.timestamp).getTime() < 7 * 864e5).length
  return { weekly, total: list.length }
})

/** 最近 7 天心情，取 emotionStore 的日历视图 */
const moodStrip = computed(() => {
  const map = new Map<string, string>()
  for (const r of emotionStore.records) {
    const key = new Date(r.timestamp).toISOString().slice(0, 10)
    if (!map.has(key)) map.set(key, r.emotion)
  }
  const out: { key: string; day: number; mood: string; title: string }[] = []
  for (let i = 6; i >= 0; i--) {
    const d = new Date()
    d.setDate(d.getDate() - i)
    const key = d.toISOString().slice(0, 10)
    const mood = map.get(key) || ''
    out.push({
      key,
      day: d.getDate(),
      mood,
      title: `${d.getMonth() + 1}/${d.getDate()} ${mood || '未记录'}`,
    })
  }
  return out
})

/* ---------- 日期分隔与时间 ---------- */

const daymarkText = computed(() => {
  const msgs = chatStore.currentMessages
  if (!msgs.length) return ''
  return new Date(msgs[0].timestamp).toLocaleDateString('zh-CN', {
    month: 'long',
    day: 'numeric',
    weekday: 'short',
  })
})

const formatClock = (date: Date) =>
  new Date(date).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false })

/** 同一发言人且间隔 3 分钟内合并成一组，只显示一次头像与名字 */
const isGroupStart = (index: number) => {
  const list = chatStore.currentMessages
  const cur = list[index]
  const prev = list[index - 1]
  if (!cur) return false
  if (!prev) return true
  if (prev.role !== cur.role) return true
  const gap = Math.abs(new Date(cur.timestamp).getTime() - new Date(prev.timestamp).getTime())
  return gap > 3 * 60000
}

/* ---------- 消息内搜索 ---------- */

const isSearchHit = (message: Message) => {
  const q = searchQuery.value.trim().toLowerCase()
  return !!q && (message.content || '').toLowerCase().includes(q)
}

const hitCount = computed(() => chatStore.currentMessages.filter(isSearchHit).length)

const searchHint = computed(() => {
  if (!searchQuery.value.trim()) return ''
  return `${hitCount.value} 处`
})

const toggleSearch = () => {
  searchOpen.value = !searchOpen.value
  if (searchOpen.value) {
    nextTick(() => searchInputRef.value?.focus())
  } else {
    searchQuery.value = ''
  }
}

const closeSearch = () => {
  searchOpen.value = false
  searchQuery.value = ''
}

watch(hitCount, count => {
  if (searchQuery.value.trim() && count > 0) {
    nextTick(() => {
      const el = messagesContainer.value?.querySelector('.msg.is-hit')
      el?.scrollIntoView({ block: 'center', behavior: 'smooth' })
    })
  }
})

/* ---------- 滚动 ---------- */

const onStreamScroll = () => {
  const el = messagesContainer.value
  if (!el) return
  const gap = el.scrollHeight - el.scrollTop - el.clientHeight
  showJumpLatest.value = gap > 120
  if (gap <= 120) pendingNewCount.value = 0
}

const jumpToLatest = () => {
  scrollToBottom(true)
  pendingNewCount.value = 0
  showJumpLatest.value = false
}

const autoResize = () => {
  if (!textareaRef.value) return
  textareaRef.value.style.height = 'auto'
  textareaRef.value.style.height = Math.min(textareaRef.value.scrollHeight, 144) + 'px'
}

// 压缩逻辑已抽到 lib/image.ts（个人空间换头像也要用）

const addImagesFromFiles = async (files: FileList | File[]) => {
  const imageFiles = Array.from(files).filter(f => f.type.startsWith('image/'))
  for (const file of imageFiles.slice(0, 4 - pendingImages.value.length)) {
    const compressed = await compressImage(file)
    pendingImages.value.push(compressed)
  }
}

const handleFileSelect = (e: Event) => {
  const input = e.target as HTMLInputElement
  if (input.files?.length) addImagesFromFiles(input.files)
  input.value = ''
}

const handlePaste = async (e: ClipboardEvent) => {
  const items = Array.from(e.clipboardData?.items ?? [])
  const imageItems = items.filter(i => i.type.startsWith('image/'))
  if (!imageItems.length) return
  e.preventDefault()
  for (const item of imageItems.slice(0, 4 - pendingImages.value.length)) {
    const blob = item.getAsFile()
    if (blob) {
      const compressed = await compressImage(blob)
      pendingImages.value.push(compressed)
    }
  }
}

const removeImage = (index: number) => {
  pendingImages.value.splice(index, 1)
}

const openImagePreview = (src: string) => {
  previewImage.value = src
}

const refreshSuggestions = async () => {
  if (!currentCompanion.value || !chatStore.currentMessages.length) return
  const history = chatStore.currentMessages.slice(-6).map(m => ({ role: m.role, content: m.content }))
  const suggestions = await fetchSuggestions(
    currentCompanion.value.systemPrompt || '你是一个温柔体贴的陪伴者。',
    history,
  )
  if (suggestions.length) dynamicSuggestions.value = suggestions
}

const scrollToBottom = (smooth = false) => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTo({
        top: messagesContainer.value.scrollHeight,
        behavior: smooth ? 'smooth' : 'auto',
      })
    }
  })
}

const selectConversation = async (id: string) => {
  shouldTypeLast.value = false
  openMenuId.value = ''
  menuUpId.value = ''
  chatStore.selectConversation(id, companionId.value)
  scrollToBottom()
  try {
    await chatStore.loadMessages(id)
    scrollToBottom(true)
    if (chatStore.currentMessages.length) refreshSuggestions()
  } catch (e) {
    chatStore.error = `历史消息加载失败：${(e as Error).message}`
  }
}

/**
 * 新对话（懒创建）：只清空当前选择，不发请求。
 * 首次发送消息时才 POST /conversations，避免侧栏堆一堆空的「新对话」。
 */
const createNewConversation = () => {
  chatStore.startDraft()
  messageInput.value = ''
  pendingImages.value = []
  openMenuId.value = ''
  menuUpId.value = ''
  autoResize()
  railOpen.value = false
  nextTick(() => textareaRef.value?.focus())
}

/** 删除前用弹窗给出会话标题和首句预览，删完自动选中剩余最新一条 */
const deleteTarget = ref<Conversation | null>(null)
const deletingConv = ref(false)
const deleteConvError = ref('')

const confirmDelete = (conv: Conversation) => {
  deleteConvError.value = ''
  deleteTarget.value = conv
}

const closeDeleteDialog = () => {
  if (deletingConv.value) return
  deleteTarget.value = null
  deleteConvError.value = ''
}

const doDeleteConversation = async () => {
  const conv = deleteTarget.value
  if (!conv || deletingConv.value) return
  deletingConv.value = true
  deleteConvError.value = ''
  try {
    await chatStore.deleteConversation(conv.id)
    toast.success('对话已删除')
    deleteTarget.value = null
    const rest = chatStore.getConversationsByCompanion(companionId.value)
    if (rest.length) {
      await selectConversation(rest[0].id)
    } else {
      chatStore.startDraft()
      scrollToBottom()
    }
  } catch (e) {
    deleteConvError.value = `删除失败：${(e as Error).message}`
  } finally {
    deletingConv.value = false
  }
}

const closeDrawers = () => {
  railOpen.value = false
  if (window.innerWidth <= 980) panelOpen.value = false
}

const useQuickReply = (text: string) => {
  messageInput.value = text
  sendMessage()
}

/** 伴侣头像首字与失败兜底已收进 AvatarImage 组件（按 seed 稳定生成），此处不再需要 */

/** 落库失败等非致命错误只在页面顶部提示，不打断聊天 */
const dataWarning = ref('')

/**
 * 把待发送的图片（base64）逐张上传到 Java 换 URL。
 * 图片双轨：base64 给 Python 视觉链路，URL 落 MySQL（message.images 只存 URL 数组）。
 */
const uploadPendingImages = async (images?: string[]): Promise<string[]> => {
  if (!images?.length) return []
  return Promise.all(images.map(src => (src.startsWith('data:') ? uploadImage(src) : src)))
}

// ── Core fix: single isTyping flag + streamingContent, no placeholder bubbles ──
const sendMessage = async () => {
  if ((!messageInput.value.trim() && !pendingImages.value.length) || isTyping.value || !currentCompanion.value) return

  const content = messageInput.value.trim()
  const images = pendingImages.value.length ? [...pendingImages.value] : undefined
  messageInput.value = ''
  pendingImages.value = []
  autoResize()

  isTyping.value = true
  resetStream()
  dataWarning.value = ''

  let assistantReply = ''

  try {
    // 懒创建：会话不存在时用首条消息做标题，只建一次
    const conversation = await chatStore.ensureConversation(
      companionId.value,
      chatStore.deriveTitle(content, images),
    )
    const conversationId = conversation.id

    chatStore.addMessage(conversationId, 'user', content, images)
    railOpen.value = false

    // 上传图片（失败不阻塞聊天：内存里仍用 base64 展示，只是这次不落 URL）
    let imageUrls: string[] = []
    try {
      imageUrls = await uploadPendingImages(images)
    } catch (uploadError) {
      dataWarning.value = `图片上传失败，本次消息的图片不会同步到服务端：${(uploadError as Error).message}`
    }
    scrollToBottom(true)

    const history = chatStore.currentMessages.slice(-13, -1).map(m => ({
      role: m.role,
      content: m.content,
      images: m.images,
    }))
    const systemPrompt = currentCompanion.value.systemPrompt || '你是一个温柔体贴的陪伴者。'

    assistantReply = await sendStreaming(
      content,
      systemPrompt,
      history,
      () => scrollToBottom(),
      images,
      enableRAG.value,
      userStore.userId,
      companionId.value,
    )

    chatStore.addMessage(conversationId, 'assistant', assistantReply)
    // 刚生成的这条用打字机补完，历史消息不受影响
    shouldTypeLast.value = true

    // 流式结束后落库：user + assistant 两条，generate=false 只落库不调 AI（P0-5 方案 A）
    try {
      await chatStore.saveMessages(
        conversationId,
        { content, images: imageUrls },
        { content: assistantReply },
      )
    } catch (saveError) {
      dataWarning.value = `消息已显示，但保存到服务端失败（刷新后会丢失）：${(saveError as Error).message}`
    }

    // 亲密度失败不影响聊天
    companionStore.increaseIntimacy(companionId.value, 2).catch(() => undefined)

    // Refresh context-aware suggestions after each exchange
    refreshSuggestions()
  } catch (error) {
    console.error('AI 服务错误:', error)
    // 401/403/429/网络错误分别提示，避免把鉴权失败渲染成「检查网络」（P2-5 动作 2）
    const errorMessage = describeChatError(error)

    // 流式失败：把错误气泡显示出来，并只落 user 消息（assistant 没有内容可落）
    if (chatStore.currentConversationId) {
      chatStore.addMessage(chatStore.currentConversationId, 'assistant', errorMessage)
      try {
        const imageUrls = await uploadPendingImages(images).catch(() => [] as string[])
        await chatStore.saveMessage(chatStore.currentConversationId, 'user', content, imageUrls)
      } catch {
        // 落库失败不覆盖原始错误提示
      }
    } else {
      // 会话都没建成（Java 不可用）：把输入还原给用户，避免内容凭空消失
      messageInput.value = content
      pendingImages.value = images ? [...images] : []
      dataWarning.value = `无法创建对话：${error instanceof Error ? error.message : String(error)}`
    }
    companionStore.increaseIntimacy(companionId.value, 1).catch(() => undefined)
  } finally {
    isTyping.value = false
    resetStream()
    scrollToBottom(true)
  }
}

const copyMessage = async (content: string) => {
  try {
    await navigator.clipboard.writeText(content)
    toast.success('已复制')
  } catch {
    toast.error('复制失败，请手动选择文本')
  }
}

/** 正在保存的那条消息 id，用于按钮置灰防重复点击 */
const savingNoteId = ref('')

/**
 * 把一条 AI 回复存为笔记。
 *
 * 标题不落库，由笔记页从正文首行派生（见 lib/note.ts）。
 * conversationId 是「从对话存下来」的唯一凭据，后端会校验归属当前用户。
 * 保存后不跳转，不打断当前对话。
 */
const saveMessageAsNote = async (message: Message) => {
  const conversationId = chatStore.currentConversationId
  if (!conversationId) {
    // 草稿态（还没发过消息）后端没有会话可挂，先提示，不静默丢 conversationId
    toast.info('先发一条消息，再保存为笔记')
    return
  }

  savingNoteId.value = message.id
  try {
    await noteStore.addNote({
      content: message.content,
      companionId: companionId.value,
      conversationId,
    })
    toast.success('已存为笔记，可在「随笔」里查看')
  } catch (e) {
    toast.error(`保存失败：${(e as Error).message}`)
  } finally {
    savingNoteId.value = ''
  }
}

/** 进入聊天页：补伴侣详情 → 拉该伴侣的会话 → 选中最近一条并加载消息 */
const initConversation = async () => {
  if (!companionStore.getCompanionById(companionId.value)) {
    const companion = await companionStore.loadCompanion(companionId.value)
    if (!companion) {
      router.push('/square')
      return
    }
  }
  try {
    // 预览预取最近 15 条，不阻塞首屏
    await chatStore.loadConversations(companionId.value, false, 15)
  } catch (e) {
    chatStore.error = `会话列表加载失败：${(e as Error).message}`
  }

  chatStore.setCompanionConversation(companionId.value)
  if (chatStore.currentConversationId) {
    await selectConversation(chatStore.currentConversationId)
  }
  scrollToBottom()

  // 右栏数据：记忆与轨迹是全局口径，失败不打断聊天
  memoryStore.loadMemories().catch(() => undefined)
  emotionStore.loadMoods(30).catch(() => undefined)
}

onMounted(() => {
  initConversation()
})

watch(companionId, async newId => {
  if (!newId) return
  if (!companionStore.getCompanionById(newId)) {
    const loaded = await companionStore.loadCompanion(newId)
    if (!loaded) return
  }
  railQuery.value = ''
  closeSearch()
  await chatStore.loadConversations(newId, false, 15)
  chatStore.setCompanionConversation(newId)
  if (chatStore.currentConversationId) {
    await selectConversation(chatStore.currentConversationId)
  } else {
    scrollToBottom()
  }
})

watch(() => chatStore.currentMessages.length, () => scrollToBottom(true))

watch(panelOpen, open => {
  if (open && window.innerWidth <= 980) railOpen.value = false
})
watch(railOpen, open => {
  if (open && window.innerWidth <= 980) panelOpen.value = false
})

/* ---------- 断点切换：清掉移动端抽屉残状态 ---------- */
const MOBILE_BREAKPOINT = 640

/** 从移动端拉回桌面时，汉堡、抽屉、遮罩不能继续生效 */
const syncBreakpointState = () => {
  if (window.innerWidth > MOBILE_BREAKPOINT) railOpen.value = false
  openMenuId.value = ''
  menuUpId.value = ''
}

/** 点空白处 / Esc 关闭消息菜单，避免菜单悬在页面上 */
const onDocumentClick = (event: MouseEvent) => {
  if (!openMenuId.value) return
  const target = event.target as HTMLElement | null
  if (target?.closest('.msg__menu') || target?.closest('.msg__more')) return
  openMenuId.value = ''
}

const onDocumentKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape') {
    if (pickerOpen.value) {
      pickerOpen.value = false
      return
    }
    openMenuId.value = ''
  }
}

window.addEventListener('resize', syncBreakpointState, { passive: true })
document.addEventListener('click', onDocumentClick)
document.addEventListener('keydown', onDocumentKeydown)

onMounted(() => {
  syncBreakpointState()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', syncBreakpointState)
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onDocumentKeydown)
})
</script>


<style scoped>
/* ==========================================================================
   对话室：两栏 + 可收起关系栏
   ========================================================================== */

.chat {
  display: grid;
  grid-template-columns: 272px minmax(0, 1fr) 336px;
  height: 100dvh;
  overflow: hidden;
  background: var(--bg);
  color: var(--text);
  transition: grid-template-columns 220ms var(--ease);
}

.chat.is-quiet {
  grid-template-columns: 272px minmax(0, 1fr) 64px;
}

.chat-scrim {
  display: none;
}

/* ============ 左：会话栏 ============ */

.chat-side {
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--bg-soft);
  border-right: 1px solid var(--line);
}

.rail__head {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-4) var(--sp-4) var(--sp-3);
}

.rail-brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 0;
  color: var(--text-strong);
  background: none;
  border: 0;
  cursor: pointer;
  border-radius: var(--r-sm);
}

/* 品牌徽章自带宽高，旧的小圆点样式不再需要 */

.rail-companion {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin: 0 var(--sp-3) var(--sp-2);
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg);
  text-align: left;
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.rail-companion:hover {
  border-color: var(--primary-line);
  background: var(--bg-tint);
}

.rail-companion__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.rail-companion__name {
  font-family: var(--serif);
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.3;
}

.rail-companion__trait {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.rail-newline {
  padding: 0 var(--sp-3) var(--sp-2);
}

.rail-newchat {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  min-height: 40px;
  border: 1px solid var(--primary);
  border-radius: var(--r-md);
  background: var(--primary);
  color: var(--on-primary);
  font-size: var(--fs-sm);
  font-weight: 500;
  box-shadow: var(--shadow-brand);
  cursor: pointer;
  transition: background var(--dur) var(--ease);
}

.rail-newchat:hover {
  background: var(--primary-hover);
  border-color: var(--primary-hover);
}

.rail-search {
  padding: 0 var(--sp-3) var(--sp-3);
}

.rail-search input {
  width: 100%;
  min-height: 36px;
  padding: 0 var(--sp-3);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg-sunk);
  color: var(--text);
  font-size: var(--fs-xs);
}

.rail-search input::placeholder {
  color: var(--muted-dim);
}

.rail-search input:focus {
  outline: none;
  border-color: var(--primary-line);
}

.rail-list {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  padding: 0 var(--sp-2) var(--sp-3);
}

.rail-group {
  padding: 10px var(--sp-2) 4px;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.1em;
  color: var(--muted-dim);
}

.conv {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  width: 100%;
  padding: 9px 12px;
  border: 0;
  border-radius: var(--r-sm);
  background: none;
  text-align: left;
  cursor: pointer;
  transition: background var(--dur) var(--ease);
}

.conv:hover {
  background: var(--bg-raise);
}

.conv[aria-current='true'] {
  background: var(--bg-hover);
  box-shadow: inset 2px 0 0 var(--primary);
}

.conv.is-draft {
  border: 1px dashed var(--line-strong);
  background: none;
  box-shadow: none;
  cursor: default;
}

.conv__body {
  display: block;
  min-width: 0;
  padding-right: 22px;
}

.conv__top {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.conv__name {
  font-size: var(--fs-sm);
  font-weight: 500;
  color: var(--text-strong);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.conv__time {
  margin-left: auto;
  flex: 0 0 auto;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  white-space: nowrap;
}

.conv__last {
  display: block;
  margin-top: 1px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.conv__del {
  position: absolute;
  top: 50%;
  right: 6px;
  transform: translateY(-50%);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border: 0;
  border-radius: var(--r-sm);
  background: var(--bg-soft);
  color: var(--muted-dim);
  opacity: 0;
  transition: opacity 140ms var(--ease), color var(--dur) var(--ease);
}

.conv:hover .conv__del,
.conv:focus-within .conv__del {
  opacity: 1;
}

.conv__del:hover {
  color: var(--primary);
}

.rail-empty {
  margin: 0;
  padding: 24px 12px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  text-align: center;
  line-height: 1.7;
}

.rail-nav {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 4px;
  padding: var(--sp-2) var(--sp-3);
  border-top: 1px solid var(--line-soft);
  background: var(--bg-raise);
}

.rail-nav a {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 32px;
  border-radius: var(--r-sm);
  font-size: var(--fs-xs);
  color: var(--muted);
  text-decoration: none;
}

.rail-nav a:hover {
  background: var(--bg-hover);
  color: var(--primary);
}

.rail-me {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-3) var(--sp-4);
  border-top: 1px solid var(--line);
}

.rail-me__text {
  min-width: 0;
  flex: 1;
}

.rail-me__name {
  font-size: var(--fs-sm);
  font-weight: 500;
  color: var(--text);
}

.rail-me__sub {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ============ 中：对话区 ============ */

.chat-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background: var(--bg);
}

.chat-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3);
  padding: 10px var(--sp-5);
  border-bottom: 1px solid var(--line);
  background: rgba(250, 247, 242, 0.94);
  backdrop-filter: blur(10px);
}

/* 汉堡只在移动端出现；.icon-btn 的 display:inline-flex 定义在后面，
   这里必须用两级选择器，否则会被覆盖成常显 */
.chat-head .chat-head__burger {
  display: none;
}

.chat-peer {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  min-width: 0;
}

.chat-peer__copy {
  min-width: 0;
}

.chat-peer__name {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.3;
}

.chat-peer__tag {
  padding: 1px 8px;
  border-radius: var(--r-pill);
  background: var(--primary-soft);
  color: var(--primary);
  font-family: var(--sans);
  font-size: var(--fs-xs);
  font-weight: 400;
}

.chat-peer__meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.chat-peer__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
}

.chat-peer__cat {
  color: var(--muted-dim);
}

.chat-head__right {
  display: flex;
  align-items: center;
  gap: 2px;
  margin-left: auto;
}

.chat-search {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: 1 1 200px;
  min-height: 34px;
  padding: 0 10px;
  border: 1px solid var(--primary-line);
  border-radius: var(--r-sm);
  background: var(--bg-soft);
  color: var(--muted-dim);
}

.chat-search input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: none;
  color: var(--text);
  font-size: var(--fs-sm);
}

.chat-search input:focus {
  outline: none;
}

.chat-search span {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  white-space: nowrap;
}

.chat-search__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border: 0;
  border-radius: 4px;
  background: none;
  color: var(--muted-dim);
  cursor: pointer;
}

.chat-search__close:hover {
  background: var(--bg-hover);
  color: var(--text-strong);
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid transparent;
  border-radius: var(--r-sm);
  background: none;
  color: var(--muted);
  cursor: pointer;
  transition: color var(--dur) var(--ease), background var(--dur) var(--ease),
    border-color var(--dur) var(--ease);
}

.icon-btn:hover {
  color: var(--text-strong);
  background: var(--bg-soft);
  border-color: var(--line);
}

.icon-btn[aria-pressed='true'] {
  color: var(--primary);
  background: var(--primary-soft);
  border-color: var(--primary-line);
}

/* ---- 消息流 ---- */

.chat-stream {
  position: relative;
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: var(--sp-5) var(--sp-5);
}

.chat-stream__inner {
  max-width: 800px;
  margin: 0 auto;
}

.daymark {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin: 0 0 var(--sp-5);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.daymark::before,
.daymark::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--line-soft);
}

.chat-msgs {
  display: flex;
  flex-direction: column;
}

.msg {
  display: flex;
  gap: 10px;
  margin-bottom: 3px;
}

.msg--start {
  margin-top: 15px;
}

.msg--me {
  flex-direction: row-reverse;
}

.msg__avatar {
  visibility: hidden;
}

.msg--start .msg__avatar {
  visibility: visible;
}

.msg__body {
  position: relative;
  display: flex;
  flex-direction: column;
  min-width: 0;
  max-width: min(86%, 616px);
}

.msg--me .msg__body {
  align-items: flex-end;
}

.msg__meta {
  display: flex;
  align-items: baseline;
  gap: 6px;
  margin: 0 0 4px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.msg--me .msg__meta {
  flex-direction: row-reverse;
}

.msg__who {
  font-weight: 500;
  color: var(--muted);
}

.msg__line {
  display: flex;
  align-items: center;
  gap: 2px;
  min-width: 0;
}

.msg--me .msg__line {
  flex-direction: row-reverse;
}

.msg__text {
  min-width: 0;
  padding: 10px 14px;
  border: 1px solid var(--line);
  border-radius: 12px;
  border-bottom-left-radius: 4px;
  background: var(--bg-soft);
  color: var(--text);
  font-size: var(--fs-sm);
  line-height: 1.72;
  word-break: break-word;
  box-shadow: var(--shadow-1);
}

.msg--me .msg__text {
  border-color: var(--primary-line);
  border-bottom-left-radius: 12px;
  border-bottom-right-radius: 4px;
  background: var(--primary-soft);
  color: var(--text-strong);
  box-shadow: none;
}

.msg.is-hit .msg__text {
  animation: hit 1.6s var(--ease);
}

@keyframes hit {
  0%,
  100% {
    box-shadow: var(--shadow-1);
  }
  20% {
    box-shadow: 0 0 0 3px var(--primary-line);
  }
}

.msg__plain {
  margin: 0;
  white-space: pre-wrap;
}

.msg__images {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}

.msg__image {
  padding: 0;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  overflow: hidden;
  background: none;
  cursor: pointer;
}

.msg__image img {
  display: block;
  width: 120px;
  height: 120px;
  object-fit: cover;
}

.msg__more {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border: 0;
  border-radius: var(--r-sm);
  background: none;
  color: var(--muted-dim);
  opacity: 0;
  cursor: pointer;
  transition: opacity 140ms var(--ease), background var(--dur) var(--ease), color var(--dur) var(--ease);
}

.msg:hover .msg__more,
.msg:focus-within .msg__more,
.msg__more[aria-expanded='true'] {
  opacity: 1;
}

.msg__more:hover {
  background: var(--bg-hover);
  color: var(--primary);
}

.msg__menu {
  position: absolute;
  top: 100%;
  right: 30px;
  z-index: 12;
  min-width: 132px;
  padding: 4px;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  box-shadow: var(--shadow-2);
}

.msg--me .msg__menu {
  right: auto;
  left: 30px;
}

/* 靠近滚动区底部时向上展开，避免菜单被裁掉 */
.msg__menu.is-up {
  top: auto;
  bottom: 100%;
  margin-bottom: 4px;
}

.msg__menu button {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-height: 34px;
  padding: 0 10px;
  border: 0;
  border-radius: var(--r-sm);
  background: none;
  color: var(--text);
  font-size: var(--fs-sm);
  text-align: left;
  cursor: pointer;
}

.msg__menu button:hover {
  background: var(--bg-hover);
}

.msg__menu button[disabled] {
  opacity: 0.45;
  cursor: not-allowed;
}

.chat-warn {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: var(--sp-4);
  padding: 8px 12px;
  border: 1px solid var(--primary-line);
  border-radius: var(--r-sm);
  background: var(--primary-soft);
  font-size: var(--fs-xs);
  color: var(--primary);
}

/* ---- 欢迎屏 ---- */

.chat-welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: var(--sp-16) var(--sp-5) var(--sp-8);
  text-align: center;
}

.chat-welcome h2 {
  margin: var(--sp-5) 0 0;
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
}

.chat-welcome p {
  margin: 6px 0 var(--sp-6);
  max-width: 24em;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted-dim);
}

.chat-welcome__suggests {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  max-width: 36em;
}

.chip {
  padding: 7px 14px;
  border: 1px solid var(--line);
  border-radius: var(--r-pill);
  background: var(--bg-soft);
  color: var(--muted);
  font-size: var(--fs-sm);
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), color var(--dur) var(--ease),
    background var(--dur) var(--ease);
}

.chip:hover {
  border-color: var(--primary-line);
  background: var(--primary-soft);
  color: var(--primary);
}

/* ---- 回到最新 ---- */

.jump-latest {
  position: sticky;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  display: block;
  margin: 0 auto;
  padding: 6px 14px;
  border: 0;
  border-radius: var(--r-pill);
  background: var(--ink);
  color: var(--on-ink);
  font-size: var(--fs-xs);
  box-shadow: var(--shadow-2);
  cursor: pointer;
}

.jump-latest:hover {
  background: var(--primary);
}

/* ---- 输入区 ---- */

.chat-composer {
  position: relative;
  z-index: 3;
  padding: 12px var(--sp-5);
  border-top: 1px solid var(--line);
  background: var(--bg);
}

.chat-composer__inner {
  max-width: 800px;
  margin: 0 auto;
}

.composer-images {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: var(--sp-2);
}

.composer-image {
  position: relative;
  width: 56px;
  height: 56px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  overflow: hidden;
}

.composer-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.composer-image__del {
  position: absolute;
  top: 2px;
  right: 2px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border: 0;
  border-radius: 50%;
  background: rgba(22, 19, 15, 0.7);
  color: #fff;
  cursor: pointer;
}

.composer-shell {
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  transition: border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}

.composer-shell.is-focused {
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.composer-input {
  display: block;
  width: 100%;
  min-height: 44px;
  max-height: 144px;
  padding: 12px 16px 0;
  border: 0;
  background: none;
  color: var(--text);
  font-family: inherit;
  font-size: var(--fs-sm);
  line-height: 1.6;
  resize: none;
}

.composer-input::placeholder {
  color: var(--muted-dim);
}

.composer-input:focus {
  outline: none;
}

.composer-bar {
  display: flex;
  align-items: center;
  gap: 2px;
  min-height: 36px;
  padding: 0 8px 8px;
}

.composer-ico {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border: 0;
  border-radius: var(--r-sm);
  background: none;
  color: var(--muted);
  cursor: pointer;
}

.composer-ico:hover {
  background: var(--bg-hover);
  color: var(--text-strong);
}

.composer-ico[disabled] {
  opacity: 0.4;
  cursor: not-allowed;
}

.hidden-input {
  display: none;
}

.distill-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 26px;
  padding: 0 9px;
  border: 1px solid var(--line);
  border-radius: var(--r-pill);
  background: var(--bg);
  color: var(--muted);
  font-size: var(--fs-xs);
  cursor: pointer;
}

.distill-toggle[disabled] {
  opacity: 0.55;
  cursor: not-allowed;
}

.composer-hint {
  margin-left: auto;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  white-space: nowrap;
}

.composer-hint kbd {
  padding: 0 4px;
  border: 1px solid var(--line);
  border-radius: 3px;
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--muted);
}

.composer-send {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  min-height: 30px;
  padding: 0 12px;
  margin-left: 8px;
  border: 0;
  border-radius: var(--r-sm);
  background: var(--ink);
  color: var(--on-ink);
  font-size: var(--fs-sm);
  font-weight: 500;
  cursor: pointer;
}

.composer-send:hover:not([disabled]) {
  background: var(--primary);
}

.composer-send[disabled] {
  background: var(--bg-sunk);
  color: var(--muted-dim);
  cursor: not-allowed;
}

.composer-foot {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  margin-top: var(--sp-2);
}

.composer-rag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: var(--fs-xs);
  color: var(--muted);
  cursor: pointer;
}

.composer-hint--foot {
  margin-left: auto;
}

/* ============ 右：关系面板 ============ */

.panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  background: var(--bg-soft);
  border-left: 1px solid var(--line);
}

.panel__full {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}

.chat.is-quiet .panel__full {
  display: none;
}

.panel__strip {
  display: none;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: var(--sp-3) 0;
}

.chat.is-quiet .panel__strip {
  display: flex;
}

.panel__mini-ring {
  position: relative;
  width: 46px;
  height: 46px;
  margin-bottom: 8px;
}

.panel__mini-ring b {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--serif);
  font-size: var(--fs-xs);
  color: var(--text-strong);
}

.panel__strip .icon-btn {
  width: 42px;
  height: 42px;
}

.panel__head {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-4) var(--sp-4) var(--sp-3);
  border-bottom: 1px solid var(--line-soft);
}

.panel__head-text {
  min-width: 0;
  flex: 1;
}

.panel__name {
  font-family: var(--serif);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.3;
}

.panel__meta {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.panel__head .icon-btn {
  width: 28px;
  height: 28px;
}

.panel__bond {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: var(--sp-4) 0 var(--sp-2);
}

.panel__bond-text {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.panel__bond-num {
  display: flex;
  align-items: baseline;
  gap: 1px;
  font-family: var(--serif);
  font-size: 30px;
  font-weight: 600;
  line-height: 1;
  color: var(--text-strong);
}

.panel__bond-num span {
  font-size: var(--fs-sm);
  font-weight: 400;
  color: var(--muted-dim);
}

.panel__bond-text p {
  margin: 2px 0 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.panel__tabs {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 3px;
  margin: 0 var(--sp-4) var(--sp-3);
  padding: 3px;
  border-radius: var(--r-md);
  background: var(--bg-hover);
}

.panel__tabs button {
  min-height: 32px;
  padding: 0 2px;
  border: 0;
  border-radius: var(--r-sm);
  background: none;
  color: var(--muted);
  font-size: 13px;
  white-space: nowrap;
  cursor: pointer;
}

.panel__tabs button[aria-selected='true'] {
  background: var(--bg-soft);
  color: var(--text-strong);
  font-weight: 500;
  box-shadow: var(--shadow-1);
}

.panel__body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  padding: 0 var(--sp-4) var(--sp-5);
}

.panel__scope {
  margin: 0 0 var(--sp-3);
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.panel__text--dim {
  color: var(--muted-dim);
}

.panel__more--btn {
  width: 100%;
  margin-top: var(--sp-3);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg-soft);
  font: inherit;
  cursor: not-allowed;
  opacity: 0.6;
}

.form-error {
  margin: var(--sp-3) 0 0;
  padding: 8px 10px;
  border: 1px solid var(--danger);
  border-radius: var(--r-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: var(--fs-sm);
}

.panel__mems {
  display: flex;
  flex-direction: column;
}

.panel__mem {
  padding: 11px 0;
  border-bottom: 1px solid var(--line-soft);
}

.panel__mem:last-child {
  border-bottom: 0;
}

.panel__mem-kind {
  font-family: var(--mono);
  font-size: var(--fs-xs);
  color: var(--accent);
}

.panel__mem-text {
  margin: 3px 0 0;
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--text);
}

.panel__empty,
.panel__text {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.7;
  color: var(--muted-dim);
}

.panel__stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-3);
}

.panel__stat {
  padding: 10px 12px;
  border: 1px solid var(--line-soft);
  border-radius: var(--r-md);
  background: var(--bg);
}

.panel__stat b {
  display: block;
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  line-height: 1.2;
  color: var(--text-strong);
}

.panel__stat span {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.panel__label {
  margin: var(--sp-5) 0 var(--sp-2);
  font-family: var(--mono);
  font-size: var(--fs-xs);
  letter-spacing: 0.1em;
  color: var(--muted-dim);
}

.panel__label:first-child {
  margin-top: 0;
}

.panel__moods {
  display: flex;
  gap: 4px;
  margin-top: var(--sp-2);
}

.panel__mood {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.panel__mood i {
  width: 100%;
  height: 24px;
  border-radius: var(--r-sm);
  background: var(--bg-sunk);
}

.panel__mood[data-mood='happy'] i {
  background: var(--amber, #8a5f14);
  opacity: 0.25;
}

.panel__mood[data-mood='neutral'] i {
  background: var(--accent);
  opacity: 0.25;
}

.panel__mood[data-mood='anxious'] i {
  background: var(--violet, #6b5390);
  opacity: 0.25;
}

.panel__mood[data-mood='sad'] i {
  background: var(--slate, #4d6175);
  opacity: 0.25;
}

.panel__mood[data-mood='angry'] i {
  background: var(--primary);
  opacity: 0.2;
}

.panel__chip {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: var(--r-pill);
  background: var(--bg-hover);
  font-size: var(--fs-xs);
  color: var(--muted);
}

.panel__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.panel__more {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 34px;
  margin-top: var(--sp-4);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  font-size: var(--fs-sm);
  color: var(--muted);
  text-decoration: none;
}

.panel__more:hover {
  border-color: var(--line-strong);
  color: var(--text-strong);
}

/* ---- 图片预览 ---- */

.img-preview {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--sp-8);
  background: rgba(22, 19, 15, 0.82);
  cursor: zoom-out;
}

.img-preview img {
  max-width: 100%;
  max-height: 100%;
  border-radius: var(--r-md);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 180ms var(--ease);
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.msg-enter-active {
  transition: opacity 200ms var(--ease), transform 200ms var(--ease);
}

.msg-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

/* ============ 伴侣选择器 ============ */

.picker-layer {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: grid;
  place-items: center;
  padding: var(--sp-6);
  background: rgba(22, 19, 15, 0.46);
  backdrop-filter: blur(3px);
}

.picker-card {
  display: flex;
  width: 100%;
  max-width: 560px;
  max-height: min(640px, calc(100dvh - 48px));
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--bg-soft);
  box-shadow: var(--shadow-2);
}

.picker-card:focus {
  outline: none;
}

.picker-head {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-5) var(--sp-5) var(--sp-4);
}

.picker-head h2 {
  min-width: 0;
  flex: 1;
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-lg);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.4;
}

.picker-body {
  min-height: 0;
  overflow-y: auto;
  padding: 0 var(--sp-5) var(--sp-5);
}

.picker-hint {
  margin: 0;
  padding: var(--sp-6) 0;
  text-align: center;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
}

.picker-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--sp-3);
}

.picker-item {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  min-width: 0;
  padding: var(--sp-3);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  text-align: left;
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.picker-item:hover {
  border-color: var(--primary-line);
  background: var(--bg-tint);
}

.picker-item.is-active {
  border-color: var(--primary-line);
  background: var(--primary-soft);
}

.picker-item__text {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 2px;
}

.picker-item__name {
  overflow: hidden;
  font-family: var(--serif);
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.picker-item__trait {
  overflow: hidden;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.picker-foot {
  display: flex;
  justify-content: flex-end;
  padding: var(--sp-3) var(--sp-5) var(--sp-4);
  border-top: 1px solid var(--line);
  background: var(--bg);
}

.picker-create {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 36px;
  padding: 0 var(--sp-4);
  border: 1px solid var(--line-strong);
  border-radius: var(--r-md);
  background: var(--bg-soft);
  color: var(--text);
  font-size: var(--fs-sm);
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), background var(--dur) var(--ease);
}

.picker-create:hover {
  border-color: var(--primary-line);
  background: var(--bg-tint);
  color: var(--primary);
}

/* ============ 响应式：统一 980 / 640 ============ */

@media (max-width: 980px) {
  .chat,
  .chat.is-quiet {
    grid-template-columns: 252px minmax(0, 1fr);
  }

  .panel {
    position: fixed;
    top: 0;
    right: 0;
    bottom: 0;
    z-index: 70;
    width: min(336px, 90vw);
    transform: translateX(102%);
    transition: transform 220ms var(--ease);
    box-shadow: var(--shadow-2);
  }

  .panel.is-open {
    transform: none;
  }

  .panel__strip {
    display: none !important;
  }

  .chat.is-quiet .panel__full {
    display: flex;
  }

  .chat-scrim {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 65;
    background: rgba(22, 19, 15, 0.36);
    backdrop-filter: blur(2px);
  }
}

@media (max-width: 640px) {
  .picker-layer {
    align-items: end;
    padding: 0;
  }

  .picker-card {
    max-width: none;
    max-height: 86dvh;
    border-radius: var(--r-lg) var(--r-lg) 0 0;
    padding-bottom: env(safe-area-inset-bottom);
  }

  .picker-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .chat,
  .chat.is-quiet {
    grid-template-columns: minmax(0, 1fr);
  }

  .chat-side {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    z-index: 70;
    width: min(300px, 86vw);
    transform: translateX(-102%);
    transition: transform 220ms var(--ease);
    box-shadow: var(--shadow-2);
  }

  .chat-side.is-open {
    transform: none;
  }

  .chat-scrim {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 65;
    background: rgba(22, 19, 15, 0.36);
    backdrop-filter: blur(2px);
  }

  .chat-head .chat-head__burger {
    display: inline-flex;
  }

  .chat-head {
    padding: 8px var(--sp-4);
    gap: var(--sp-2);
  }

  .chat-peer__tag {
    display: none;
  }

  .chat-stream {
    padding: var(--sp-4);
  }

  .msg__body {
    max-width: 86%;
  }

  .chat-composer {
    padding: 10px var(--sp-4) max(10px, env(safe-area-inset-bottom));
  }

  .composer-hint {
    display: none;
  }

  .composer-hint--foot {
    display: none;
  }

  .chat-search {
    flex: 1 1 100%;
    order: 10;
  }
}

@media (prefers-reduced-motion: reduce) {
  .chat,
  .panel,
  .chat-side,
  .picker-card,
  .msg-enter-active,
  .fade-enter-active,
  .fade-leave-active {
    transition: none !important;
  }
}
</style>
