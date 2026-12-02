import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3000,
    watch: {
      // 编辑器/工具写入文件时会先在同目录建 .xxx.tmpdir 临时目录，
      // Windows 上对这些目录的 watch 会报 EBUSY 直接把 dev server 打挂。
      ignored: ['**/*.tmpdir/**', '**/*.tmp', '**/.~*'],
    },
  },
  optimizeDeps: {
    noDiscovery: true,
  },
})
