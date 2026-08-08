<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="健康看板"
      description="全部渠道状态矩阵（×最近5次），连续失败≥3标红闪烁，支持手动恢复"
      :tags="['FR-6.4', 'HealthDashboard', 'A4 阶段']"
      todo-text="核心：状态灯矩阵 + 时间选择器(1h/24h/7d) + 自动禁用浮层「手动恢复」按钮"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-health-overview', path: '/admin/health' })
</script>
