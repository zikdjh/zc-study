<template>
  <div
    class="admin-sidebar"
    :class="{
      'is-collapsed': adminStore.sidebarCollapsed,
      'is-mobile-open': mobileOpen,
    }"
  >
    <!-- Logo 区 -->
    <div class="sidebar-logo" @click="goDashboard">
      <div class="logo-icon">
        <t-icon name="logo-codepen" size="22px" />
      </div>
      <transition name="fade">
        <span v-if="!adminStore.sidebarCollapsed" class="logo-text">
          Agent Study
        </span>
      </transition>
    </div>

    <!-- 菜单区 -->
    <div class="sidebar-menu-wrapper">
      <t-menu
        :value="adminStore.activeMenuKey"
        :collapsed="adminStore.sidebarCollapsed"
        theme="light"
        expand-type="normal"
        @change="onMenuChange"
      >
        <template v-for="item in adminStore.menuTree" :key="item.key">
          <!-- 分割线 -->
          <t-menu-divider v-if="item.divider" />

          <!-- 无子菜单：直接跳转 -->
          <t-menu-item
            v-else-if="!item.children || item.children.length === 0"
            :value="item.key"
            @click="navigate(item.path)"
          >
            <template #icon v-if="item.icon">
              <t-icon :name="item.icon" />
            </template>
            <span>{{ item.title }}</span>
            <t-badge
              v-if="item.badge"
              :count="item.badge"
              class="menu-badge"
            />
          </t-menu-item>

          <!-- 有子菜单：Submenu -->
          <t-submenu
            v-else
            :value="item.key"
          >
            <template #icon v-if="item.icon">
              <t-icon :name="item.icon" />
            </template>
            <template #title>{{ item.title }}</template>

            <t-menu-item
              v-for="child in item.children"
              :key="child.key"
              :value="child.key"
              @click="navigate(child.path)"
            >
              <template #icon v-if="child.icon">
                <t-icon :name="child.icon" />
              </template>
              <span>{{ child.title }}</span>
              <t-badge
                v-if="child.badge"
                :count="child.badge"
                class="menu-badge"
              />
            </t-menu-item>
          </t-submenu>
        </template>
      </t-menu>
    </div>

    <!-- 底部版本信息 -->
    <div class="sidebar-footer">
      <transition name="fade">
        <div v-if="!adminStore.sidebarCollapsed" class="footer-content">
          <div class="version">v{{ runtimeConfig.public.appVersion }}</div>
          <div class="env-tag" :class="envTagClass">
            {{ runtimeConfig.public.appProfile === 'local' ? '本地演示' : 'Web 版' }}
          </div>
        </div>
      </transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { AdminMenuItem } from '~/types'

withDefaults(defineProps<{ mobileOpen?: boolean }>(), {
  mobileOpen: false,
})

const runtimeConfig = useRuntimeConfig()
const adminStore = useAdminStore()
const router = useRouter()
const route = useRoute()

const envTagClass = computed(() => ({
  'env-web': runtimeConfig.public.appProfile !== 'local',
  'env-local': runtimeConfig.public.appProfile === 'local',
}))

// 初始化时根据当前路由设置 activeMenu
onMounted(() => {
  adminStore.restoreFromStorage()
  syncActiveKey()
})
watch(() => route.fullPath, syncActiveKey, { immediate: false })

function syncActiveKey() {
  const path = route.path
  // 按深度优先匹配最具体的菜单路径
  let bestMatch: AdminMenuItem | null = null
  let bestLen = 0
  const walk = (items: AdminMenuItem[]) => {
    for (const it of items) {
      if (it.path && path.startsWith(it.path) && it.path.length > bestLen) {
        bestMatch = it
        bestLen = it.path.length
      }
      if (it.children) walk(it.children)
    }
  }
  walk(adminStore.menuTree)
  if (bestMatch) {
    adminStore.setActiveMenuKey((bestMatch as AdminMenuItem).key)
  }
}

function onMenuChange(key: string) {
  adminStore.setActiveMenuKey(key)
}

function navigate(path?: string) {
  if (path) router.push(path)
}

function goDashboard() {
  router.push('/admin/dashboard')
}
</script>

<style scoped>
.admin-sidebar {
  height: 100%;
  width: 232px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: #ffffff;
  border-right: 1px solid #e5e7eb;
  transition: width 0.25s ease;
  overflow: hidden;
}

.admin-sidebar.is-collapsed {
  width: 64px;
}

.sidebar-logo {
  height: 60px;
  min-height: 60px;
  display: flex;
  align-items: center;
  padding: 0 18px;
  gap: 10px;
  border-bottom: 1px solid #f1f5f9;
  cursor: pointer;
  user-select: none;
}

.logo-icon {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: #fff;
  flex-shrink: 0;
}

.logo-text {
  font-size: 16px;
  font-weight: 700;
  color: #1e293b;
  white-space: nowrap;
  overflow: hidden;
}

.sidebar-menu-wrapper {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
}

.sidebar-menu-wrapper :deep(.t-menu) {
  padding: 4px 8px;
  background: transparent;
}

.sidebar-menu-wrapper :deep(.t-menu-item) {
  margin: 2px 0;
  border-radius: 8px;
}

.sidebar-menu-wrapper :deep(.t-menu-item.t-is-active) {
  background: linear-gradient(90deg, rgba(99, 102, 241, 0.1), transparent);
  color: #4f46e5;
  font-weight: 600;
}

.menu-badge {
  margin-left: 8px;
}

.sidebar-footer {
  padding: 10px 16px;
  border-top: 1px solid #f1f5f9;
  min-height: 56px;
}

.footer-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.version {
  font-size: 11px;
  color: #94a3b8;
  font-family: 'JetBrains Mono', monospace;
}

.env-tag {
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
}

.env-tag.env-web {
  background: #ecfeff;
  color: #0891b2;
}

.env-tag.env-local {
  background: #fef3c7;
  color: #b45309;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
