import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'

import App from './App.vue'
import router from './router'
import { seedDevCredentials } from './lib/api'
import { useAuthStore } from './stores/auth'
import './style.css'

// 仅开发环境：以 VITE_DEV_TOKEN 注入联调凭证（生产构建内为 no-op）
seedDevCredentials()

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)

// 401 拦截器只清 localStorage 并发事件；这里把 Pinia store 同步为空，
// 否则路由守卫的 isLoggedIn 仍为 true，会把 /login 重定向回 /overview，形成无限刷新。
window.addEventListener('rag-auth-expired', () => {
  const auth = useAuthStore(pinia)
  auth.token = ''
  auth.user = null
})

app.use(router)
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')