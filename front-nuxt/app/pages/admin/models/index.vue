<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="渠道列表"
      description="管理所有 LLM/Search/Embedding 模型渠道，支持协议、分组、状态筛选"
      :tags="['FR-6.1', 'CRUD', 'A1 阶段']"
      todo-text="核心：ModelServiceTable 组件 + 筛选栏 + 行操作（编辑/删除/一键测试/多 Key）"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-models-list', path: '/admin/models' })
</script>
