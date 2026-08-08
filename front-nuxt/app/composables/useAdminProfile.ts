// ============================================================
// useAdminProfile：双版本兼容 + 角色守卫 composable
// ============================================================

/**
 * 管理端专用：双版本兼容检测 + 角色守卫工具
 * - Web 版（appProfile='web'）：正常渲染管理端页面
 * - 本地版（appProfile='local'）：禁止访问 /admin/*，重定向到学生端
 */
export function useAdminProfile() {
  const runtimeConfig = useRuntimeConfig()
  const userStore = useUserStore()
  const router = useRouter()

  /** 当前运行环境是否为本地版 */
  const isLocal = computed<boolean>(() => runtimeConfig.public.appProfile === 'local')

  /** 是否为 Web 部署版 */
  const isWeb = computed<boolean>(() => runtimeConfig.public.appProfile === 'web')

  /** 是否为管理员（ADMIN/SUPER_ADMIN）且已登录 */
  const isAdmin = computed<boolean>(() => userStore.isLoggedIn && userStore.isAdmin)

  /** 应用版本号 */
  const appVersion = computed<string>(() => runtimeConfig.public.appVersion)

  /**
   * 本地版守卫：如果在本地版环境访问 /admin/*，强制 302 重定向
   * 前端第一层拦截；后端 Controller 也会返回 404/403（双保险）
   */
  const redirectIfLocal = () => {
    if (isLocal.value) {
      if (import.meta.client) {
        window.location.replace('/student/dashboard')
      } else {
        // SSR 端：使用 navigateTo 302
        return navigateTo('/student/dashboard', { redirectCode: 302, replace: true })
      }
    }
    return null
  }

  /**
   * 管理员角色守卫：非管理员访问 /admin/* 强制重定向
   * @param toLogin 未登录时跳登录页，否则跳学生端
   */
  const redirectIfNotAdmin = (toLogin = true) => {
    if (!userStore.isLoggedIn) {
      const redirect = toLogin
        ? navigateTo(`/login?redirect=${encodeURIComponent(useRoute().fullPath)}`, { replace: true })
        : navigateTo('/student/dashboard', { replace: true })
      return redirect
    }
    if (!userStore.isAdmin) {
      return navigateTo('/student/dashboard', { replace: true })
    }
    return null
  }

  /**
   * 组合守卫：本地版拦截 + 管理员校验
   * 路由中间件中直接返回即可
   */
  const guardAdminRoute = () => {
    const localGuard = redirectIfLocal()
    if (localGuard) return localGuard
    const roleGuard = redirectIfNotAdmin()
    if (roleGuard) return roleGuard
    return null
  }

  return {
    isLocal,
    isWeb,
    isAdmin,
    appVersion,
    redirectIfLocal,
    redirectIfNotAdmin,
    guardAdminRoute,
  }
}
