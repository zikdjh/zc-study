<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="渠道健康详情"
      description="耗时折线图、HTTP 状态饼图、错误分类、失败请求详情（Headers/Body 前2KB）"
      :tags="['HealthTimeline', 'CSV 导出', 'A4 阶段']"
      todo-text="核心：ECharts 折线+饼图 + HealthTimeline 最近5次 + 失败请求展开 + 导出 CSV"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-health-detail', path: '/admin/health/:code' })
</script>
