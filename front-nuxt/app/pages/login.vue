<template>
  <div class="login-page">
    <div class="login-bg">
      <div class="login-decoration" />
    </div>

    <div class="login-container">
      <div class="login-card">
        <!-- 品牌区 -->
        <div class="login-brand">
          <div class="brand-logo">
            <t-icon name="logo-codepen" size="40px" />
          </div>
          <h1 class="brand-title">Agent Study</h1>
          <p class="brand-subtitle">个性化学习资源多智能体系统 · Web 管理端</p>
        </div>

        <!-- 登录表单 -->
        <t-form
          ref="formRef"
          :data="formData"
          :rules="rules"
          label-align="top"
          class="login-form"
          @submit="onSubmit"
        >
          <t-form-item label="邮箱" name="email">
            <t-input
              v-model="formData.email"
              placeholder="请输入邮箱账号"
              size="large"
              clearable
              :prefix-icon="UserIcon"
            />
          </t-form-item>

          <t-form-item label="密码" name="password">
            <t-input
              v-model="formData.password"
              type="password"
              placeholder="请输入密码"
              size="large"
              :prefix-icon="LockIcon"
              @keydown.enter="onSubmit"
            />
          </t-form-item>

          <t-space class="form-extra" align="center" size="16px">
            <t-checkbox v-model="formData.remember">记住我</t-checkbox>
            <t-link theme="primary" size="small" @click="onForgot">忘记密码？</t-link>
          </t-space>

          <t-button
            type="submit"
            theme="primary"
            block
            size="large"
            :loading="submitting"
            class="login-btn"
          >
            {{ submitting ? '登录中...' : '登 录' }}
          </t-button>

          <!-- 演示模式快捷登录 -->
          <div class="demo-login">
            <t-divider align="center">演示模式（开发环境）</t-divider>
            <t-space size="8px" direction="vertical" style="width: 100%">
              <t-button block variant="outline" @click="fillDemo('SUPER_ADMIN')">
                超级管理员 admin@demo.com
              </t-button>
              <t-button block variant="outline" @click="fillDemo('ADMIN')">
                管理员 op@demo.com
              </t-button>
              <t-button block variant="outline" @click="fillDemo('STUDENT')">
                学生 student@demo.com
              </t-button>
            </t-space>
          </div>
        </t-form>

        <div class="login-footer">
          <span>© 2026 Agent Study · v{{ runtimeConfig.public.appVersion }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { FormInstanceFunctions, FormRule } from 'tdesign-vue-next'
import { UserIcon, LockOnIcon } from 'tdesign-vue-next/es/next/icon'
import { MessagePlugin } from 'tdesign-vue-next'
import type { UserInfo, UserRole } from '~/types'

const runtimeConfig = useRuntimeConfig()
const route = useRoute()
const router = useRouter()

const userStore = useUserStore()
const permissionStore = usePermissionStore()

const formRef = ref<FormInstanceFunctions>()
const submitting = ref(false)

const formData = ref({
  email: '',
  password: '',
  remember: true,
})

const rules: Record<string, FormRule[]> = {
  email: [
    { required: true, message: '请输入邮箱', type: 'error' },
    { email: true, message: '请输入有效的邮箱地址', type: 'warning' },
  ],
  password: [
    { required: true, message: '请输入密码', type: 'error' },
    { min: 6, message: '密码长度至少 6 位', type: 'warning' },
  ],
}

const UserIcon = UserIcon
const LockIcon = LockOnIcon

/**
 * 登录提交（当前 Mock：根据邮箱后缀/名称返回角色）
 * TODO: 接入后端 POST /api/admin/v1/auth/login 或 /api/v1/auth/login
 */
const onSubmit = async ({ validateResult }: { validateResult: boolean }) => {
  if (!validateResult) return
  submitting.value = true
  try {
    // ---- Mock 登录逻辑（后端接口就绪后替换为 useHttp().adminApi.post('/auth/login', formData)）----
    await new Promise((r) => setTimeout(r, 600))
    const email = formData.value.email.toLowerCase()

    let role: UserRole = 'STUDENT'
    let userName = '学员'
    if (email.includes('super') || email.startsWith('admin')) role = 'SUPER_ADMIN'
    else if (email.startsWith('op') || email.includes('admin@')) role = 'ADMIN'

    if (role === 'SUPER_ADMIN') userName = '超级管理员'
    else if (role === 'ADMIN') userName = '运营管理员'

    const mockUser: UserInfo = {
      id: 1,
      userId: `user-${Date.now()}`,
      userName,
      userEmail: formData.value.email,
      userRole: role,
      avatarUrl: '',
      status: 'ENABLED',
      createdAt: new Date().toISOString(),
    }
    const mockToken = 'mock-jwt-' + btoa(encodeURIComponent(JSON.stringify(mockUser)))
    // ------------------------------------------------------------------------

    userStore.setLoginResult(mockToken, mockUser)
    await permissionStore.loadPermissions()

    MessagePlugin.success(`欢迎回来，${userName}！`)

    // 跳转：带 redirect 参数就跳 redirect，否则按角色跳对应仪表盘
    const redirect = (route.query.redirect as string) || ''
    const fallback = userStore.isAdmin ? '/admin/dashboard' : '/student/dashboard'
    const target = redirect || fallback
    setTimeout(() => router.replace(target), 200)
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : '登录失败，请稍后重试'
    MessagePlugin.error(msg)
  } finally {
    submitting.value = false
  }
}

/**
 * 演示模式：一键填入账号
 */
const fillDemo = (role: UserRole) => {
  const map: Record<UserRole, { email: string; password: string }> = {
    SUPER_ADMIN: { email: 'admin@demo.com', password: 'Admin@123' },
    ADMIN: { email: 'op@demo.com', password: 'Admin@123' },
    STUDENT: { email: 'student@demo.com', password: 'Study@123' },
  }
  formData.value = { ...map[role], remember: true }
  // 自动触发登录
  nextTick(() => formRef.value?.submit())
}

const onForgot = () => {
  MessagePlugin.info('请联系超级管理员重置密码')
}
</script>

<style scoped>
.login-page {
  position: fixed;
  inset: 0;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #eef2ff 0%, #e0f2fe 50%, #f5f3ff 100%);
}

.login-bg {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}

.login-decoration {
  position: absolute;
  top: -120px;
  right: -120px;
  width: 520px;
  height: 520px;
  border-radius: 50%;
  background: radial-gradient(circle at 30% 30%, rgba(99, 102, 241, 0.25), transparent 60%);
  filter: blur(20px);
}

.login-container {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 440px;
  padding: 24px;
}

.login-card {
  background: #fff;
  border-radius: 16px;
  padding: 40px 36px 28px;
  box-shadow:
    0 10px 40px rgba(15, 23, 42, 0.08),
    0 2px 8px rgba(15, 23, 42, 0.04);
}

.login-brand {
  text-align: center;
  margin-bottom: 32px;
}

.brand-logo {
  width: 64px;
  height: 64px;
  margin: 0 auto 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: #fff;
  border-radius: 16px;
  box-shadow: 0 8px 24px rgba(99, 102, 241, 0.3);
}

.brand-title {
  font-size: 26px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 6px;
  letter-spacing: 0.5px;
}

.brand-subtitle {
  font-size: 13px;
  color: #64748b;
  margin: 0;
}

.login-form {
  margin-bottom: 16px;
}

.form-extra {
  width: 100%;
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.login-btn {
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  margin-top: 8px;
}

.demo-login {
  margin-top: 12px;
}

.login-footer {
  margin-top: 24px;
  text-align: center;
  font-size: 12px;
  color: #94a3b8;
}
</style>
