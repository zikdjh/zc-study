<template>
  <div class="admin-layout">
    <!-- 本地版拦截（双保险，middleware 第一层兜底） -->
    <template v-if="showContent">
      <AdminSidebar />
      <div class="layout-main">
        <AdminHeader />
        <main class="layout-content">
          <slot />
        </main>
      </div>
    </template>

    <!-- 加载中 / 无权限兜底占位 -->
    <div v-else class="layout-loading">
      <t-loading indicator size="medium" />
      <p>正在跳转...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * AdminLayout：管理员端主布局（侧边栏 + 顶栏 + 内容）
 *
 * - 路由路径以 `/admin/` 开头的页面全部通过此 Layout；
 * - 在 setup 阶段执行「本地版拦截 + 管理员角色校验」（第二层兜底）；
 * - 内容区通过默认 slot 渲染对应页面组件。
 */
import AdminSidebar from './AdminSidebar.vue'
import AdminHeader from './AdminHeader.vue'

const userStore = useUserStore()
const { redirectIfLocal, redirectIfNotAdmin } = useAdminProfile()
const route = useRoute()

const showContent = ref(false)

onMounted(() => {
  // 第一层：本地版 302 重定向
  const localGuard = redirectIfLocal()
  if (localGuard) return

  // 第二层：管理员角色校验
  const roleGuard = redirectIfNotAdmin()
  if (roleGuard) return

  // 设置面包屑、激活菜单等
  showContent.value = true
})

// SSR 侧同步执行守卫（避免 SSR 渲染出管理端 HTML 给本地版）
definePageMeta({
  middleware: [],
  name: 'AdminLayout',
})
// 仅用于提示：实际守卫由 auth.global.ts + 本组件 mounted 完成
void route
void userStore
</script>

<style scoped>
.admin-layout {
  width: 100%;
  height: 100%;
  display: flex;
  background: #f8fafc;
}

.layout-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.layout-content {
  flex: 1;
  padding: 20px 24px 24px;
  overflow: auto;
  background: #f8fafc;
}

.layout-loading {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: #64748b;
  font-size: 14px;
  background: #f8fafc;
}
</style>
