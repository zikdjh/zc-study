<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="测试任务详情"
      description="查看某次测试任务的执行明细：子任务耗时、失败详情、日志下载"
      :tags="['A3 阶段']"
      todo-text="核心：任务状态总览 + 每子任务卡片 + 失败详情折叠 + 日志下载"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-test-task-detail', path: '/admin/test/tasks/:id' })
</script>
