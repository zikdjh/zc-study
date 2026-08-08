// ============================================================
// 用户 Store：管理登录态、用户信息、Token
// ============================================================
import { defineStore } from 'pinia'
import type { UserInfo, UserRole } from '~/types'

interface UserState {
  token: string | null
  userInfo: UserInfo | null
  loginTime: number | null
}

const TOKEN_KEY = 'agent-study:token'
const USER_INFO_KEY = 'agent-study:user-info'

export const useUserStore = defineStore('user', {
  state: (): UserState => ({
    token: null,
    userInfo: null,
    loginTime: null,
  }),

  getters: {
    isLoggedIn(state): boolean {
      return !!state.token && !!state.userInfo
    },

    userId(state): string {
      return state.userInfo?.userId ?? ''
    },

    userName(state): string {
      return state.userInfo?.userName ?? '未登录'
    },

    userRole(state): UserRole | null {
      return state.userInfo?.userRole ?? null
    },

    /** 是否为管理员角色（ADMIN 或 SUPER_ADMIN） */
    isAdmin(state): boolean {
      const role = state.userInfo?.userRole
      return role === 'ADMIN' || role === 'SUPER_ADMIN'
    },

    /** 是否为超级管理员 */
    isSuperAdmin(state): boolean {
      return state.userInfo?.userRole === 'SUPER_ADMIN'
    },

    /** 是否为学生角色 */
    isStudent(state): boolean {
      return state.userInfo?.userRole === 'STUDENT'
    },
  },

  actions: {
    /**
     * 登录成功后设置用户信息
     */
    setLoginResult(token: string, userInfo: UserInfo) {
      this.token = token
      this.userInfo = userInfo
      this.loginTime = Date.now()
      this.persist()
    },

    /**
     * 从持久化存储恢复登录态
     */
    restoreFromStorage() {
      if (import.meta.server) return
      try {
        const token = localStorage.getItem(TOKEN_KEY)
        const userInfoStr = localStorage.getItem(USER_INFO_KEY)
        if (token && userInfoStr) {
          this.token = token
          this.userInfo = JSON.parse(userInfoStr) as UserInfo
          this.loginTime = this.loginTime ?? Date.now()
        }
      } catch (e) {
        console.warn('[userStore] restoreFromStorage failed:', e)
        this.clearLogin()
      }
    },

    /**
     * 更新用户信息（部分字段）
     */
    updateUserInfo(partial: Partial<UserInfo>) {
      if (this.userInfo) {
        this.userInfo = { ...this.userInfo, ...partial }
        this.persist()
      }
    },

    /**
     * 退出登录
     */
    logout() {
      this.clearLogin()
    },

    /**
     * 清除登录态
     */
    clearLogin() {
      this.token = null
      this.userInfo = null
      this.loginTime = null
      if (import.meta.client) {
        localStorage.removeItem(TOKEN_KEY)
        localStorage.removeItem(USER_INFO_KEY)
      }
    },

    /**
     * 持久化到 localStorage
     */
    persist() {
      if (import.meta.server) return
      try {
        if (this.token) {
          localStorage.setItem(TOKEN_KEY, this.token)
        }
        if (this.userInfo) {
          localStorage.setItem(USER_INFO_KEY, JSON.stringify(this.userInfo))
        }
      } catch (e) {
        console.warn('[userStore] persist failed:', e)
      }
    },
  },
})
