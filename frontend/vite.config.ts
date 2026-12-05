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
    // 与生产 nginx 同一套路径契约：前端只用相对路径 /java-api、/ai-api、/uploads，
    // 真实后端地址只在这里（dev）和 nginx.conf（prod）各出现一次。
    // 不这样写就会出现「dev 正常、打包后跨域」。
    proxy: {
      '/java-api': {
        target: 'http://127.0.0.1:8081',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/java-api/, ''),
      },
      '/ai-api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/ai-api/, ''),
      },
      // Java 上传的图片静态资源，与 /uploads/** 同源
      '/uploads': {
        target: 'http://127.0.0.1:8081',
        changeOrigin: true,
      },
    },
  },
  optimizeDeps: {
    noDiscovery: true,
  },
})
