<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="测试历史"
      description="查询历史测试任务，支持按渠道/类型/结果/时间范围筛选"
      :tags="['FR-6.5', 'P1', 'A3 阶段']"
      todo-text="核心：表格列（时间/渠道/类型/结果/耗时/操作人）+ 详情抽屉"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-test-history', path: '/admin/test/history' })
</script>
