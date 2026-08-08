<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="测试工作台"
      description="单渠道 5 类测试：连通性/鉴权/模型可用性/协议兼容/多 Key，实时结果面板 + 日志"
      :tags="['FR-6.3', 'T1~T5', 'A3 阶段']"
      todo-text="核心：TestWorkbench 组件 + 5 TestResultCard + ProgressSteps(5) + LogViewer + 重试按钮"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-test-workbench', path: '/admin/test' })
</script>
