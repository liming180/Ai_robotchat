<template>
  <div class="auth-page">
    <div class="auth">
      <!-- ===== 左：品牌面 ===== -->
      <aside class="auth__brand">
        <div class="auth__top">
          <router-link class="brand" to="/">
            <BrandMark size="lg" subtitle="ZHAOMU" />
          </router-link>
        </div>

        <div class="auth__mid">
          <h1 class="auth__quote">它记得你<em>上周没说完</em>的那句话。</h1>
          <p class="auth__sub">多位性格不同的伴侣随时在线，聊过的每一件事都会变成它认识你的方式。</p>
          <ul class="auth__trust">
            <li>长期记忆，越聊越懂你</li>
            <li>支持文字与图片</li>
            <li>情绪轨迹可回看</li>
            <li>对话仅你可见，随时可删</li>
          </ul>
        </div>

        <p class="auth__foot">© 2026 朝暮 · 一个会记住你的陪伴者</p>
      </aside>

      <!-- ===== 右：表单 ===== -->
      <section class="auth__panel">
        <div class="auth__form">
          <h2 class="auth__title">{{ isLogin ? '欢迎回来' : '创建账号' }}</h2>
          <p class="auth__hint">{{ isLogin ? '继续上次没聊完的话题。' : '注册后即刻开始第一段对话。' }}</p>

          <div class="seg" role="tablist" aria-label="登录或注册">
            <button type="button" role="tab" :aria-selected="isLogin" @click="switchMode(true)">登录</button>
            <button type="button" role="tab" :aria-selected="!isLogin" @click="switchMode(false)">注册</button>
          </div>

          <div v-if="errorMessage" class="form-error" role="alert">
            <AlertCircle :size="14" />
            <span>{{ errorMessage }}</span>
          </div>

          <form class="field-stack" @submit.prevent="isLogin ? handleLogin() : registerStep === 1 ? verifyEmail() : completeRegister()">
            <div class="field">
              <label class="field__label" for="email">邮箱</label>
              <div class="input">
                <Mail :size="16" />
                <input
                  id="email"
                  v-model="form.email"
                  type="email"
                  placeholder="you@example.com"
                  autocomplete="email"
                />
              </div>
            </div>

            <div v-if="isLogin" class="field">
              <label class="field__label" for="pwd">
                <span>密码</span>
              </label>
              <div class="input">
                <Lock :size="16" />
                <input
                  id="pwd"
                  v-model="form.password"
                  :type="showPwd ? 'text' : 'password'"
                  placeholder="请输入密码"
                  autocomplete="current-password"
                />
                <button type="button" class="input__eye" :aria-label="showPwd ? '隐藏密码' : '显示密码'" @click="showPwd = !showPwd">
                  <Eye v-if="showPwd" :size="16" />
                  <EyeOff v-else :size="16" />
                </button>
              </div>
            </div>

            <template v-else-if="registerStep === 1">
              <div class="field">
                <label class="field__label" for="code">验证码</label>
                <div class="code-row">
                  <div class="input">
                    <KeyRound :size="16" />
                    <input id="code" v-model="form.code" type="text" placeholder="6 位验证码" inputmode="numeric" />
                  </div>
                  <BaseButton variant="ghost" size="sm" :disabled="countdown > 0" @click="sendEmailCode">
                    {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
                  </BaseButton>
                </div>
                <small v-if="codeHint" class="field__hint">{{ codeHint }}</small>
              </div>
            </template>

            <template v-else>
              <div class="field">
                <label class="field__label" for="name">用户名</label>
                <div class="input">
                  <UserRound :size="16" />
                  <input id="name" v-model="form.name" type="text" placeholder="请输入用户名" autocomplete="nickname" />
                </div>
              </div>
              <div class="field">
                <label class="field__label" for="pwd">设置密码</label>
                <div class="input">
                  <Lock :size="16" />
                  <input
                    id="pwd"
                    v-model="form.password"
                    :type="showPwd ? 'text' : 'password'"
                    placeholder="至少 6 位"
                    autocomplete="new-password"
                  />
                  <button type="button" class="input__eye" :aria-label="showPwd ? '隐藏密码' : '显示密码'" @click="showPwd = !showPwd">
                    <Eye v-if="showPwd" :size="16" />
                    <EyeOff v-else :size="16" />
                  </button>
                </div>
              </div>
              <div class="field">
                <label class="field__label" for="pwd2">再输一次密码</label>
                <div class="input">
                  <Lock :size="16" />
                  <input id="pwd2" v-model="form.confirmPassword" type="password" placeholder="再次输入密码" autocomplete="new-password" />
                </div>
              </div>
            </template>

            <div class="row-between">
              <label v-if="isLogin" class="check"><input v-model="remember" type="checkbox" />记住我</label>
              <label v-else class="check"><input v-model="agreed" type="checkbox" />我已阅读并同意服务条款</label>
              <span class="row-note">{{ isLogin ? '7 天内免登录' : '' }}</span>
            </div>

            <BaseButton :variant="'ink'" block type="submit" :disabled="isLoading || (!isLogin && registerStep === 2 && !agreed)">
              <span v-if="isLoading" class="spinner" />
              <template v-else>
                {{ submitLabel }}
                <ArrowRight :size="14" />
              </template>
            </BaseButton>
          </form>

          <p v-if="!isLogin && registerStep === 2" class="back-step">
            <button type="button" class="auth__link" @click="registerStep = 1">← 返回上一步</button>
          </p>

          <p class="auth__legal">
            继续即表示同意 <button type="button" class="auth__link">服务条款</button> 与
            <button type="button" class="auth__link">隐私政策</button>。<br />
            我们不会用你的对话训练公开模型。
          </p>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { AlertCircle, ArrowRight, Eye, EyeOff, KeyRound, Lock, Mail, UserRound } from 'lucide-vue-next'
import { useUserStore } from '@/stores/user'
import { ApiError } from '@/lib/api'
import BrandMark from '@/components/nova/BrandMark.vue'
import BaseButton from '@/components/base/BaseButton.vue'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const isLogin = ref(true)
const isLoading = ref(false)
const countdown = ref(0)
const registerStep = ref(1)
const showPwd = ref(false)
const remember = ref(true)
const agreed = ref(false)
const errorMessage = ref('')
const codeHint = ref('')

const form = ref({ email: '', code: '', name: '', password: '', confirmPassword: '' })

const submitLabel = computed(() => {
  if (isLogin.value) return '登录'
  return registerStep.value === 1 ? '下一步' : '注册并进入'
})

/** 登录成功后回到来源页（守卫写入的 redirect），无来源则去首页 */
const goAfterLogin = () => {
  const redirect = route.query.redirect
  const target =
    typeof redirect === 'string' && redirect.startsWith('/') && redirect !== '/login' ? redirect : '/'
  router.push(target)
}

watch(
  () => userStore.isAuthenticated,
  v => {
    if (v) goAfterLogin()
  },
  { immediate: true },
)

const showError = (error: unknown, fallback: string) => {
  errorMessage.value = error instanceof ApiError ? error.message : fallback
  if (error instanceof ApiError && error.status >= 500) console.error(fallback, error)
}

const switchMode = (login: boolean) => {
  if (isLogin.value === login) return
  isLogin.value = login
  registerStep.value = 1
  errorMessage.value = ''
  codeHint.value = ''
  showPwd.value = false
  form.value = { email: '', code: '', name: '', password: '', confirmPassword: '' }
}

let timer: number | undefined
const sendEmailCode = async () => {
  errorMessage.value = ''
  codeHint.value = ''
  const email = form.value.email.trim()
  if (!email) {
    errorMessage.value = '请先填写邮箱'
    return
  }
  try {
    const data = await userStore.sendEmailCode(email)
    if (data.code) {
      form.value.code = data.code
      codeHint.value = `本地联调验证码：${data.code}（已自动填入）`
    } else {
      codeHint.value = `验证码已发送，${Math.round((data.expiresIn || 300) / 60)} 分钟内有效`
    }
    countdown.value = 60
    timer = window.setInterval(() => {
      countdown.value--
      if (countdown.value <= 0 && timer) clearInterval(timer)
    }, 1000)
  } catch (error) {
    showError(error, '验证码发送失败，请重试')
  }
}

const verifyEmail = () => {
  errorMessage.value = ''
  if (!form.value.email.trim()) {
    errorMessage.value = '请填写邮箱'
    return
  }
  if (!form.value.code.trim()) {
    errorMessage.value = '请填写验证码'
    return
  }
  registerStep.value = 2
}

const completeRegister = async () => {
  errorMessage.value = ''
  if (!form.value.name.trim()) {
    errorMessage.value = '请填写用户名'
    return
  }
  if (form.value.password.length < 6) {
    errorMessage.value = '密码至少 6 位'
    return
  }
  if (form.value.password !== form.value.confirmPassword) {
    errorMessage.value = '两次输入的密码不一致'
    return
  }
  isLoading.value = true
  try {
    await userStore.register({
      email: form.value.email.trim(),
      code: form.value.code.trim(),
      name: form.value.name.trim(),
      password: form.value.password,
    })
    goAfterLogin()
  } catch (error) {
    showError(error, '注册失败，请重试')
  } finally {
    isLoading.value = false
  }
}

const handleLogin = async () => {
  errorMessage.value = ''
  if (!form.value.email.trim() || !form.value.password) {
    errorMessage.value = '请填写邮箱和密码'
    return
  }
  isLoading.value = true
  try {
    await userStore.login(form.value.email.trim(), form.value.password)
    goAfterLogin()
  } catch (error) {
    showError(error, '登录失败，请重试')
  } finally {
    isLoading.value = false
  }
}

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.auth-page {
  min-height: 100dvh;
  color-scheme: light;
}

.auth {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  min-height: 100dvh;
  background: var(--bg);
}

/* ---------- 左：品牌面 ---------- */
.auth__brand {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: var(--sp-10) var(--sp-12);
  overflow: hidden;
  background: var(--bg-tint);
  border-right: 1px solid var(--line);
}

.auth__brand::before {
  content: '';
  position: absolute;
  inset: -20% -10% auto -30%;
  height: 720px;
  background: radial-gradient(circle at 40% 40%, rgba(255, 139, 114, 0.3), transparent 62%);
  pointer-events: none;
}

.auth__brand::after {
  content: '';
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(31, 27, 23, 0.045) 0.6px, transparent 0.6px);
  background-size: 8px 8px;
  pointer-events: none;
}

.auth__brand > * {
  position: relative;
  z-index: 1;
}

.auth__top {
  display: flex;
  align-items: center;
}

.auth__top .brand {
  min-height: 44px;
  text-decoration: none;
}

.auth__mid {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  max-width: 30em;
  padding: var(--sp-12) 0;
}

.auth__quote {
  margin: 0;
  font-family: var(--serif);
  font-size: clamp(30px, 3.2vw, 46px);
  font-weight: 600;
  line-height: 1.28;
  letter-spacing: -0.01em;
  color: var(--text-strong);
  text-wrap: balance;
}

.auth__quote em {
  font-style: normal;
  color: var(--primary);
}

.auth__sub {
  margin: var(--sp-6) 0 0;
  max-width: 26em;
  font-size: var(--fs-md);
  line-height: 1.8;
  color: var(--muted);
}

.auth__trust {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  margin: var(--sp-10) 0 0;
  padding: var(--sp-6) 0 0;
  border-top: 1px solid var(--line);
  list-style: none;
}

.auth__trust li {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  font-size: var(--fs-sm);
  color: var(--muted);
}

.auth__trust li::before {
  content: '';
  flex: 0 0 auto;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
}

.auth__foot {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

/* ---------- 右：表单 ---------- */
.auth__panel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--sp-10) var(--sp-8);
  background: var(--bg-soft);
  overflow-y: auto;
}

.auth__form {
  width: 100%;
  max-width: 384px;
}

.auth__title {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--fs-xl);
  font-weight: 600;
  line-height: 1.2;
  color: var(--text-strong);
}

.auth__hint {
  margin: var(--sp-2) 0 0;
  font-size: var(--fs-sm);
  color: var(--muted-dim);
}

.seg {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  margin: var(--sp-6) 0;
  padding: 4px;
  background: var(--bg-hover);
  border-radius: var(--r-md);
}

.seg button {
  min-height: 42px;
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  font: inherit;
  font-size: var(--fs-sm);
  color: var(--muted);
  cursor: pointer;
  transition: background var(--dur) var(--ease), color var(--dur) var(--ease);
}

.seg button[aria-selected='true'] {
  background: var(--bg-soft);
  color: var(--text-strong);
  font-weight: 500;
  box-shadow: var(--shadow-1);
}

.form-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: var(--sp-4);
  padding: 10px 12px;
  border: 1px solid var(--primary-line);
  border-radius: var(--r-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: var(--fs-sm);
}

.field-stack {
  display: flex;
  flex-direction: column;
}

.field {
  margin-bottom: var(--sp-4);
}

.field__label {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: var(--fs-sm);
  color: var(--text);
}

.field__hint {
  display: block;
  margin-top: 6px;
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.input {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-height: 46px;
  padding: 0 var(--sp-4);
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  transition: border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}

.input:focus-within {
  border-color: var(--primary-line);
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.input > svg {
  color: var(--muted-dim);
  flex: 0 0 auto;
}

.input input {
  flex: 1 1 auto;
  min-width: 0;
  background: none;
  border: 0;
  color: var(--text);
  font: inherit;
  font-size: var(--fs-sm);
}

.input input::placeholder {
  color: var(--muted-dim);
}

.input input:focus {
  outline: none;
}

.input__eye {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  margin-right: -6px;
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--muted-dim);
  flex: 0 0 auto;
  cursor: pointer;
}

.input__eye:hover {
  color: var(--text);
  background: var(--bg-hover);
}

.code-row {
  display: flex;
  gap: var(--sp-2);
}

.code-row .input {
  flex: 1;
  min-width: 0;
}

.code-row :deep(.btn) {
  flex-shrink: 0;
  min-width: 112px;
  font-variant-numeric: tabular-nums;
}

.row-between {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
  margin: var(--sp-2) 0 var(--sp-6);
}

.check {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  min-height: 34px;
  font-size: var(--fs-sm);
  color: var(--muted);
  cursor: pointer;
}

.check input {
  width: 16px;
  height: 16px;
  accent-color: var(--primary);
}

.row-note {
  font-size: var(--fs-xs);
  color: var(--muted-dim);
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.back-step {
  margin: var(--sp-4) 0 0;
  text-align: center;
  font-size: var(--fs-xs);
}

.auth__legal {
  margin: var(--sp-6) 0 0;
  font-size: var(--fs-xs);
  line-height: 1.8;
  color: var(--muted-dim);
  text-align: center;
}

.auth__link {
  display: inline-flex;
  align-items: center;
  padding: 0 2px;
  border: 0;
  background: transparent;
  color: var(--primary);
  font: inherit;
  font-size: var(--fs-sm);
  cursor: pointer;
}

.auth__link:hover {
  text-decoration: underline;
}

/* ---------- 响应式：统一 980 ---------- */
@media (max-width: 980px) {
  .auth {
    grid-template-columns: 1fr;
    min-height: 0;
  }

  .auth__brand {
    padding: var(--sp-6) var(--sp-5) var(--sp-8);
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }

  .auth__mid {
    padding: var(--sp-8) 0 var(--sp-4);
  }

  .auth__quote {
    font-size: 28px;
  }

  .auth__trust {
    margin-top: var(--sp-6);
  }

  .auth__foot {
    display: none;
  }

  .auth__panel {
    padding: var(--sp-8) var(--sp-5) var(--sp-12);
  }
}
</style>
