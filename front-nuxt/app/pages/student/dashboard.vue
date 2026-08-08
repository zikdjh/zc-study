<template>
  <div class="student-dashboard-placeholder">
    <div class="sdp-card">
      <div class="sdp-icon">
        <t-icon name="user-avatar" size="48px" />
      </div>
      <h2>学生端开发中</h2>
      <p>
        当前进度：<b>第 1 阶段（M1）</b> 优先完成管理端 FR-6 功能。<br />
        学生端 19 个页面将在 Gate 3（第 7–10 周）与管理端 UI 并行开发。
      </p>
      <div class="sdp-links">
        <t-button v-if="userStore.isAdmin" theme="primary" @click="router.push('/admin/dashboard')">
          <t-icon name="chevron-left" />
          返回管理端
        </t-button>
        <t-button variant="outline" @click="onLogout">退出登录</t-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { DialogPlugin, MessagePlugin } from 'tdesign-vue-next'

const userStore = useUserStore()
const router = useRouter()

const onLogout = () => {
  DialogPlugin.confirm({
    header: '确认退出登录？',
    body: '退出后需要重新登录才能访问系统。',
    theme: 'warning',
    confirmBtn: '退出',
    onConfirm: () => {
      userStore.logout()
      usePermissionStore().clear()
      router.replace('/login')
      MessagePlugin.success('已安全退出')
    },
  })
}

definePageMeta({ name: 'student-dashboard', path: '/student/dashboard' })
</script>

<style scoped>
.student-dashboard-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #f0fdf4 0%, #ecfeff 50%, #f5f3ff 100%);
  padding: 24px;
}

.sdp-card {
  background: #fff;
  border-radius: 16px;
  padding: 48px 40px;
  max-width: 560px;
  width: 100%;
  box-shadow: 0 10px 40px rgba(15, 23, 42, 0.08);
  text-align: center;
}

.sdp-icon {
  width: 88px;
  height: 88px;
  margin: 0 auto 20px;
  border-radius: 50%;
  background: linear-gradient(135deg, #dcfce7, #bbf7d0);
  color: #16a34a;
  display: flex;
  align-items: center;
  justify-content: center;
}

.sdp-card h2 {
  margin: 0 0 12px;
  font-size: 24px;
  font-weight: 700;
  color: #1e293b;
}

.sdp-card p {
  margin: 0 0 24px;
  font-size: 14px;
  color: #475569;
  line-height: 1.7;
}

.sdp-card b {
  color: #0f766e;
}

.sdp-links {
  display: flex;
  gap: 12px;
  justify-content: center;
}
</style>
