// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  srcDir: 'app/',

  // 引入模块
  modules: [
    '@tdesign-vue-next/nuxt',
    '@pinia/nuxt',
  ],

  // Pinia 持久化配置（以项目根为基准）
  pinia: {
    storesDirs: ['./app/stores/**'],
  },

  // 运行时配置（双版本兼容：Web 版 vs 本地版）
  runtimeConfig: {
    // 仅服务器端可访问
    apiSecret: '',
    public: {
      // 应用运行环境：'web'(Web部署版) | 'local'(本地版)
      appProfile: process.env.APP_PROFILE || 'web',
      // API 基础地址
      apiBase: process.env.API_BASE || 'http://localhost:8080/api',
      // 管理端 API 前缀
      adminApiPrefix: '/admin/v1',
      // 学生端 API 前缀
      studentApiPrefix: '/v1',
      // 应用版本
      appVersion: '1.0.0-web',
      // ---------- 开发调试开关 ----------
      // 开发期间禁用全部前端守卫（路由/元素/权限校验/401 踢下线）
      // 启用方式：DEV_GUARD_DISABLED=true pnpm dev
      // 注意：仅用于本地调试，生产构建请勿开启
      devGuardDisabled: process.env.DEV_GUARD_DISABLED === 'true',
    },
  },

  // 开发服务器配置
  devServer: {
    port: 3000,
    host: '0.0.0.0',
  },

  // 构建配置
  build: {
    transpile: ['tdesign-vue-next'],
  },

  // TDesign 主题配置
  tdesign: {
    theme: 'default',
  },

  // Vite 配置
  vite: {
    define: {
      __APP_VERSION__: JSON.stringify('1.0.0-web'),
    },
    server: {
      proxy: {
        '/api': {
          target: process.env.API_BASE || 'http://localhost:8080',
          changeOrigin: true,
        },
      },
    },
  },

  // 类型声明自动导入
  typescript: {
    strict: true,
    typeCheck: false,
  },

  // 自动导入配置
  imports: {
    dirs: [
      'composables/**',
      'stores/**',
    ],
  },

  // CSS 全局引入
  css: [
    'tdesign-vue-next/es/style/index.css',
  ],
})
