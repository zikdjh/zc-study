// ============================================================
// 全局路由中间件：路由级权限守卫（第 1 层）
// 规则：
// - /admin/*：必须 ADMIN/SUPER_ADMIN 角色；本地版强制重定向学生端
// - /student/*：必须已登录（STUDENT 或 ADMIN 皆可访问学生端）
// - /login：已登录用户自动跳对应仪表盘
// ============================================================
export default defineNuxtRouteMiddleware((to) => {
  const userStore = useUserStore()
  const permissionStore = usePermissionStore()
  const { isLocal } = useAdminProfile()

  // ---------------- 本地版拦截 /admin/* ----------------
  if (isLocal.value && to.path.startsWith('/admin')) {
    if (import.meta.client) {
      window.location.replace('/student/dashboard')
      return abortNavigation()
    }
    return navigateTo('/student/dashboard', { redirectCode: 302, replace: true })
  }

  // ---------------- 未登录用户 ----------------
  if (!userStore.isLoggedIn) {
    // 登录页：放行
    if (to.path === '/login' || to.path.startsWith('/login')) return
    // 其他页面：跳登录页（带 redirect）
    if (to.path !== '/') {
      return navigateTo(
        `/login?redirect=${encodeURIComponent(to.fullPath)}`,
        { replace: true },
      )
    }
    return navigateTo('/login', { replace: true })
  }

  // ---------------- 已登录：访问登录页 -> 自动跳转 ----------------
  if (to.path === '/login' || to.path === '/') {
    const target = userStore.isAdmin ? '/admin/dashboard' : '/student/dashboard'
    return navigateTo(target, { replace: true })
  }

  // ---------------- /admin/* 角色校验 ----------------
  if (to.path.startsWith('/admin')) {
    if (!userStore.isAdmin) {
      return navigateTo('/student/dashboard', { replace: true })
    }
    // 确保权限已加载（SSR + 客户端都做）
    if (!permissionStore.loaded) {
      permissionStore.restoreFromStorage()
    }
    if (!permissionStore.loaded) {
      // 异步加载权限（客户端环境）
      if (import.meta.client) {
        permissionStore.loadPermissions()
      }
    }
  }
})
