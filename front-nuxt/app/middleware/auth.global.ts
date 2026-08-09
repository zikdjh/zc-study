// ============================================================
// 全局路由中间件：路由级权限守卫（第 1 层）
// 规则：
// - /admin/*：必须 ADMIN/SUPER_ADMIN 角色；本地版强制重定向学生端
// - /student/*：必须已登录（STUDENT 或 ADMIN 皆可访问学生端）
// - /login：已登录用户自动跳对应仪表盘
//
// 开发调试：当 runtimeConfig.public.devGuardDisabled === true 时，
//           禁用本守卫，自动注入 Mock SUPER_ADMIN 登录态以便快速调试页面。
//           启用方式：DEV_GUARD_DISABLED=true pnpm dev
// ============================================================
export default defineNuxtRouteMiddleware((to) => {
  const runtimeConfig = useRuntimeConfig()
  const userStore = useUserStore()
  const permissionStore = usePermissionStore()
  const { isLocal } = useAdminProfile()

  // ---------------- ☢️ 开发模式：禁用守卫 ----------------
  if (runtimeConfig.public.devGuardDisabled) {
    // 注入 Mock SUPER_ADMIN 登录态（保证页面依赖字段全部就绪）
    if (!userStore.isLoggedIn) {
      userStore.setLoginResult('dev-mock-token', {
        id: 0,
        userId: 'dev-mock-user-id',
        userName: '开发调试员',
        userEmail: 'dev@local.mock',
        userRole: 'SUPER_ADMIN',
        status: 'ENABLED',
        createdAt: new Date().toISOString(),
      })
    }
    // 注入全部权限码（让侧边栏/按钮全部可见可点）
    if (!permissionStore.loaded) {
      permissionStore.setPermissions([
        'model:service:read',
        'model:service:create',
        'model:service:update',
        'model:service:delete',
        'model:service:test',
        'key:manage:read',
        'key:manage:create',
        'key:manage:delete',
        'health:channel:read',
        'health:channel:recover',
        'system:user:read',
        'system:user:role',
        'system:audit:read',
        'search:config:update',
      ])
    }
    // 根路径 & /login：已登录行为 → 跳管理端仪表盘
    if (to.path === '/login' || to.path === '/') {
      return navigateTo('/admin/dashboard', { replace: true })
    }
    // 其余所有路由：直接放行
    return
  }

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
