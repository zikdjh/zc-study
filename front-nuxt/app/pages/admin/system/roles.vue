<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="角色权限"
      description="角色列表（SUPER_ADMIN/ADMIN/STUDENT）+ 14 三段式权限码矩阵复选框"
      :tags="['PermissionMatrix', '14 权限码', 'A7 阶段']"
      todo-text="核心：PermissionMatrix 组件 + 角色卡片 + 保存后立即生效"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-system-roles', path: '/admin/system/roles' })
</script>
