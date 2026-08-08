<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="用户管理"
      description="查看系统用户、切换角色（ADMIN→STUDENT 二次确认）、启用/禁用账号"
      :tags="['FR-6.6', 'UserRoleTable', 'A6 阶段']"
      todo-text="核心：UserRoleTable + 角色切换二次确认（降级 ADMIN 倒计时 5s）"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-system-users', path: '/admin/system/users' })
</script>
