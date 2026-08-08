<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="审计日志"
      description="全量操作追溯：操作人/目标类型/操作类型/时间范围筛选 + 详情抽屉 + 导出"
      :tags="['FR-6.6', 'JsonDiffViewer', 'A6 阶段']"
      todo-text="核心：AuditLogTable + 详情抽屉 before/after JSON 差异高亮 + 导出 CSV"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-system-audit', path: '/admin/system/audit' })
</script>
