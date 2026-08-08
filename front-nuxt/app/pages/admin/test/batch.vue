<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="批量测试"
      description="多渠道并发执行 5 类测试，支持并发度调节、整体进度、导出报告"
      :tags="['FR-6.3', '并发 1~10', 'A3 阶段']"
      todo-text="核心：BatchTestPanel + 渠道多选 + 并发度滑块 + 每渠道状态灯 + 导出 CSV"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-test-batch', path: '/admin/test/batch' })
</script>
