<template>
  <header class="admin-header">
    <!-- 左侧：折叠按钮 + 面包屑 -->
    <div class="header-left">
      <t-button
        variant="text"
        shape="square"
        class="collapse-btn"
        @click="toggleNavigation"
      >
        <t-icon :name="mobile ? 'menu' : (adminStore.sidebarCollapsed ? 'menu-unfold' : 'menu-fold')" size="20px" />
      </t-button>

      <t-breadcrumb class="breadcrumb" :options="breadcrumbList" @item-click="onBreadcrumbClick" />
    </div>

    <!-- 右侧：帮助 / 通知 / 主题 / 用户 -->
    <div class="header-right">
      <div class="header-tools">
        <t-tooltip content="使用帮助" :show-arrow="true">
          <t-button variant="text" shape="square">
            <t-icon name="help-circle" size="18px" />
          </t-button>
        </t-tooltip>

        <t-tooltip content="消息通知" :show-arrow="true">
          <t-badge :count="adminStore.unreadAlerts" :offset="[-4, 4]">
            <t-button variant="text" shape="square" @click="onAlertsClick">
              <t-icon name="notification" size="18px" />
            </t-button>
          </t-badge>
        </t-tooltip>
      </div>

      <t-dropdown trigger="click" @click="onHeaderMenuClick">
        <div class="user-info" title="点击打开用户菜单">
          <t-avatar :size="32" class="user-avatar">
            {{ avatarText }}
          </t-avatar>
          <span class="user-name">{{ userStore.userName }}</span>
          <t-tag theme="primary" variant="light" size="small" class="role-tag">
            {{ roleText }}
          </t-tag>
        </div>

        <t-dropdown-menu>
          <t-dropdown-item value="profile">
            <template #prefix><t-icon name="user" /></template>
            个人信息
          </t-dropdown-item>
          <t-dropdown-item value="docs">
            <template #prefix><t-icon name="book" /></template>
            操作手册
          </t-dropdown-item>
          <t-dropdown-item value="audit" v-perm="'system:audit:read'">
            <template #prefix><t-icon name="file-copy" /></template>
            审计日志
          </t-dropdown-item>
          <t-dropdown-item value="settings">
            <template #prefix><t-icon name="setting" /></template>
            偏好设置
          </t-dropdown-item>
          <t-dropdown-divider />
          <t-dropdown-item value="logout" style="color:#d54941">
            <template #prefix><t-icon name="logout" /></template>
            退出登录
          </t-dropdown-item>
        </t-dropdown-menu>
      </t-dropdown>
    </div>
  </header>
</template>

<script setup lang="ts">
import type { BreadcrumbItem } from 'tdesign-vue-next'
import { MessagePlugin, DialogPlugin } from 'tdesign-vue-next'

const props = withDefaults(defineProps<{ mobile?: boolean }>(), { mobile: false })
const emit = defineEmits<{ (e: 'toggle-mobile-menu'): void }>()

const userStore = useUserStore()
const adminStore = useAdminStore()
const router = useRouter()

const avatarText = computed(() => {
  const name = userStore.userName || 'U'
  return name.charAt(0).toUpperCase()
})

const roleText = computed(() => {
  switch (userStore.userRole) {
    case 'SUPER_ADMIN':
      return '超级管理员'
    case 'ADMIN':
      return '管理员'
    default:
      return '学员'
  }
})

function toggleNavigation() {
  if (props.mobile) {
    emit('toggle-mobile-menu')
    return
  }
  adminStore.toggleSidebar()
}

/**
 * 根据当前路由自动生成面包屑
 */
const breadcrumbList = computed<BreadcrumbItem[]>(() => {
  const pathMap: Record<string, string> = {
    '/admin/dashboard': '仪表盘',
    '/admin/models': '模型接入',
    '/admin/models/new': '新增渠道',
    '/admin/test': '模型测试',
    '/admin/test/batch': '批量测试',
    '/admin/test/history': '测试历史',
    '/admin/health': '健康监控',
    '/admin/search': '搜索网关',
    '/admin/search/settings': '交叉验证',
    '/admin/system/users': '用户管理',
    '/admin/system/roles': '角色权限',
    '/admin/system/audit': '审计日志',
  }

  const list: BreadcrumbItem[] = [{ title: '首页', path: '/admin/dashboard' }]
  const route = useRoute()
  const path = route.path

  // 处理详情/编辑等动态路由
  const match = Object.keys(pathMap).find((p) => path.startsWith(p))
  if (match && match !== '/admin/dashboard') {
    // 如果是 models/:id 等，先加入父级
    if (match.startsWith('/admin/models/') && match !== '/admin/models/new') {
      list.push({ title: pathMap['/admin/models'], path: '/admin/models' })
    }
    list.push({ title: pathMap[match] || match.split('/').pop() || '' })
  }

  // 末尾项不可跳转
  if (list.length > 0) {
    list[list.length - 1].path = undefined
  }
  return list
})

function onBreadcrumbClick(e: { e: MouseEvent; item: BreadcrumbItem; index: number }) {
  if (e.item.path) {
    router.push(e.item.path)
  }
}

function onAlertsClick() {
  adminStore.clearAlerts()
  MessagePlugin.info('未读告警已清空')
  // TODO: 打开通知中心抽屉
}

function onHeaderMenuClick(value: string) {
  switch (value) {
    case 'profile':
      MessagePlugin.info('个人信息页开发中...')
      break
    case 'docs':
      MessagePlugin.info('操作手册开发中...')
      break
    case 'audit':
      router.push('/admin/system/audit')
      break
    case 'settings':
      MessagePlugin.info('偏好设置开发中...')
      break
    case 'logout':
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
      break
  }
}
</script>

<style scoped>
.admin-header {
  height: 60px;
  min-height: 60px;
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  z-index: 10;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.collapse-btn {
  color: #475569;
}

.collapse-btn:hover {
  background: #f1f5f9;
}

.breadcrumb {
  max-width: 640px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 4px;
}

.header-tools {
  display: flex;
  align-items: center;
  gap: 4px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 10px 4px 4px;
  margin-left: 8px;
  border-radius: 20px;
  cursor: pointer;
  transition: background 0.2s;
}

.user-info:hover {
  background: #f8fafc;
}

.user-avatar {
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: #fff;
  font-weight: 600;
}

.user-name {
  font-size: 14px;
  color: #1e293b;
  font-weight: 500;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.role-tag {
  line-height: 18px;
}

@media (max-width: 767px) {
  .admin-header {
    height: 52px;
    min-height: 52px;
    padding: 0 12px;
  }

  .header-left {
    gap: 8px;
  }

  .breadcrumb,
  .header-tools,
  .role-tag,
  .user-name {
    display: none;
  }

  .user-info {
    margin-left: 0;
    padding: 2px;
  }
}
</style>
