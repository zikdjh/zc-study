// ============================================================
// 管理员 Store：管理端全局 UI 状态、菜单、通知等
// ============================================================
import { defineStore } from 'pinia'
import type { AdminMenuItem } from '~/types'

interface AdminState {
  /** 侧边栏折叠状态 */
  sidebarCollapsed: boolean
  /** 当前激活的顶部菜单/面包屑路径 */
  breadcrumbs: Array<{ title: string; path?: string }>
  /** 全局通知计数（未读健康告警） */
  unreadAlerts: number
  /** 当前选中的菜单 key */
  activeMenuKey: string | null
}

/**
 * 管理端菜单配置（7 大模块 18 页面）
 * 配合 PermissionGuard 使用，无权限的子菜单会被动态过滤
 */
export const ADMIN_MENU_CONFIG: AdminMenuItem[] = [
  // ---- ① 仪表盘 ----
  {
    key: 'dashboard',
    title: '仪表盘',
    icon: 'dashboard',
    path: '/admin/dashboard',
  },
  // ---- ② 模型接入 ----
  {
    key: 'models',
    title: '模型接入',
    icon: 'link',
    permission: 'model:service:read',
    children: [
      {
        key: 'models-list',
        title: '渠道列表',
        path: '/admin/models',
        permission: 'model:service:read',
      },
      {
        key: 'models-new',
        title: '新增渠道',
        path: '/admin/models/new',
        permission: 'model:service:create',
      },
    ],
  },
  // ---- ③ 模型测试 ----
  {
    key: 'test',
    title: '模型测试',
    icon: 'play-circle',
    permission: 'model:service:test',
    children: [
      {
        key: 'test-workbench',
        title: '测试工作台',
        path: '/admin/test',
        permission: 'model:service:test',
      },
      {
        key: 'test-batch',
        title: '批量测试',
        path: '/admin/test/batch',
        permission: 'model:service:test',
      },
      {
        key: 'test-history',
        title: '测试历史',
        path: '/admin/test/history',
        permission: 'model:service:test',
      },
    ],
  },
  // ---- ④ 健康监控 ----
  {
    key: 'health',
    title: '健康监控',
    icon: 'chart-line',
    permission: 'health:channel:read',
    children: [
      {
        key: 'health-overview',
        title: '健康看板',
        path: '/admin/health',
        permission: 'health:channel:read',
      },
    ],
  },
  // ---- ⑤ 搜索网关 ----
  {
    key: 'search',
    title: '搜索网关',
    icon: 'search',
    permission: 'search:config:update',
    children: [
      {
        key: 'search-engines',
        title: '搜索引擎',
        path: '/admin/search',
        permission: 'search:config:update',
      },
      {
        key: 'search-settings',
        title: '交叉验证',
        path: '/admin/search/settings',
        permission: 'search:config:update',
      },
    ],
  },
  // ---- ⑥ 系统管理 ----
  {
    key: 'system',
    title: '系统管理',
    icon: 'setting',
    permission: 'system:user:read',
    children: [
      {
        key: 'system-users',
        title: '用户管理',
        path: '/admin/system/users',
        permission: 'system:user:read',
      },
      {
        key: 'system-roles',
        title: '角色权限',
        path: '/admin/system/roles',
        permission: 'system:user:role',
      },
      {
        key: 'system-audit',
        title: '审计日志',
        path: '/admin/system/audit',
        permission: 'system:audit:read',
      },
    ],
  },
]

const SIDEBAR_KEY = 'agent-study:admin-sidebar-collapsed'

export const useAdminStore = defineStore('admin', {
  state: (): AdminState => ({
    sidebarCollapsed: false,
    breadcrumbs: [],
    unreadAlerts: 0,
    activeMenuKey: null,
  }),

  getters: {
    /**
     * 获取过滤后（按当前用户权限）的菜单树
     */
    menuTree(): AdminMenuItem[] {
      const permissionStore = usePermissionStore()
      return permissionStore.filterMenu(ADMIN_MENU_CONFIG)
    },
  },

  actions: {
    /**
     * 切换侧边栏折叠状态
     */
    toggleSidebar() {
      this.sidebarCollapsed = !this.sidebarCollapsed
      if (import.meta.client) {
        localStorage.setItem(SIDEBAR_KEY, String(this.sidebarCollapsed))
      }
    },

    /**
     * 设置侧边栏折叠状态
     */
    setSidebarCollapsed(collapsed: boolean) {
      this.sidebarCollapsed = collapsed
      if (import.meta.client) {
        localStorage.setItem(SIDEBAR_KEY, String(collapsed))
      }
    },

    /**
     * 从 localStorage 恢复侧边栏状态
     */
    restoreFromStorage() {
      if (import.meta.server) return
      try {
        const v = localStorage.getItem(SIDEBAR_KEY)
        if (v !== null) {
          this.sidebarCollapsed = v === 'true'
        }
      } catch (e) {
        // ignore
      }
    },

    /**
     * 设置面包屑
     */
    setBreadcrumbs(items: Array<{ title: string; path?: string }>) {
      this.breadcrumbs = items
    },

    /**
     * 设置当前激活菜单 key
     */
    setActiveMenuKey(key: string) {
      this.activeMenuKey = key
    },

    /**
     * 增加未读告警计数
     */
    addUnreadAlert(n = 1) {
      this.unreadAlerts += n
    },

    /**
     * 清除未读告警
     */
    clearAlerts() {
      this.unreadAlerts = 0
    },
  },
})
