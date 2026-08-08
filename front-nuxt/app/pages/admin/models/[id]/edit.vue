<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="编辑渠道"
      description="修改渠道配置（API Key 为空表示不修改，显示脱敏值 sk-****1234）"
      :tags="['空值不修改', '脱敏', 'A1 阶段']"
      todo-text="核心：复用 ModelServiceForm；二次确认：删除/禁用高危操作"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-models-edit', path: '/admin/models/:id/edit' })
</script>
