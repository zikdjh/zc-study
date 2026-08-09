// ============================================================
// 权限 Store：管理权限码集合、权限校验
// ============================================================
import { defineStore } from 'pinia'
import type { PermissionCode } from '~/types'

interface PermissionState {
  /** 当前用户拥有的权限码集合 */
  permissions: PermissionCode[]
  /** 权限是否已加载 */
  loaded: boolean
}

const PERMISSIONS_KEY = 'agent-study:permissions'

export const usePermissionStore = defineStore('permission', {
  state: (): PermissionState => ({
    permissions: [],
    loaded: false,
  }),

  getters: {
    /**
     * 是否拥有某单项权限
     */
    hasPerm: (state) => {
      return (code: PermissionCode | string): boolean => {
        // 开发模式：禁用守卫，全部放行
        const runtimeConfig = useRuntimeConfig()
        if (runtimeConfig.public.devGuardDisabled) return true
        // 超级管理员直接放行
        const userStore = useUserStore()
        if (userStore.isSuperAdmin) return true
        return state.permissions.includes(code as PermissionCode)
      }
    },

    /**
     * 是否拥有多项权限（满足任意一项或全部）
     */
    hasPerms: (state) => {
      return (
        codes: PermissionCode[] | string[],
        mode: 'every' | 'some' = 'every',
      ): boolean => {
        // 开发模式：禁用守卫，全部放行
        const runtimeConfig = useRuntimeConfig()
        if (runtimeConfig.public.devGuardDisabled) return true
        const userStore = useUserStore()
        if (userStore.isSuperAdmin) return true
        if (!codes || codes.length === 0) return true
        const fn = mode === 'every' ? Array.prototype.every : Array.prototype.some
        return fn.call(codes, (code) => state.permissions.includes(code as PermissionCode))
      }
    },

    /**
     * 过滤出有权限的菜单项（递归）
     */
    filterMenu: (state) => {
      return <T extends { permission?: PermissionCode; children?: T[] }>(items: T[]): T[] => {
        // 开发模式：禁用守卫，全部菜单直接返回
        const runtimeConfig = useRuntimeConfig()
        if (runtimeConfig.public.devGuardDisabled) {
          return items.map((item) => {
            if (item.children && item.children.length > 0) {
              return { ...item, children: (state as PermissionState).filterMenu(item.children) as T[] }
            }
            return item
          })
        }
        const userStore = useUserStore()
        return items
          .filter((item) => {
            if (!item.permission) return true
            if (userStore.isSuperAdmin) return true
            return state.permissions.includes(item.permission)
          })
          .map((item) => {
            if (item.children && item.children.length > 0) {
              return { ...item, children: (state as PermissionState).filterMenu(item.children) as T[] }
            }
            return item
          })
      }
    },
  },

  actions: {
    /**
     * 加载权限码列表（实际项目中从接口获取）
     * 当前为 Mock：根据用户角色分配权限
     */
    async loadPermissions() {
      const userStore = useUserStore()
      if (!userStore.isLoggedIn) {
        this.setPermissions([])
        return
      }

      // Mock：根据角色分配权限
      // TODO: 接入后端接口 GET /admin/v1/permissions/my
      let perms: PermissionCode[] = []
      const role = userStore.userRole

      if (role === 'SUPER_ADMIN') {
        // 超级管理员：所有权限
        perms = [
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
        ]
      } else if (role === 'ADMIN') {
        // 普通管理员：模型相关 + 健康监控，无系统管理权限
        perms = [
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
          'search:config:update',
        ]
      } else {
        // STUDENT：无管理端权限
        perms = []
      }

      this.setPermissions(perms)
    },

    /**
     * 设置权限并持久化
     */
    setPermissions(permissions: PermissionCode[]) {
      this.permissions = permissions
      this.loaded = true
      if (import.meta.client) {
        try {
          localStorage.setItem(PERMISSIONS_KEY, JSON.stringify(permissions))
        } catch (e) {
          console.warn('[permissionStore] persist failed:', e)
        }
      }
    },

    /**
     * 从 localStorage 恢复权限
     */
    restoreFromStorage() {
      if (import.meta.server) return
      try {
        const str = localStorage.getItem(PERMISSIONS_KEY)
        if (str) {
          this.permissions = JSON.parse(str) as PermissionCode[]
          this.loaded = true
        }
      } catch (e) {
        console.warn('[permissionStore] restore failed:', e)
      }
    },

    /**
     * 清空权限
     */
    clear() {
      this.permissions = []
      this.loaded = false
      if (import.meta.client) {
        localStorage.removeItem(PERMISSIONS_KEY)
      }
    },
  },
})
