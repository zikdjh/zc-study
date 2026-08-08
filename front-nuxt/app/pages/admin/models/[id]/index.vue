<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="渠道详情"
      description="查看渠道基本信息、Key 列表、健康历史、测试历史"
      :tags="['ModelServiceDetailTabs', '4 Tab', 'A1 阶段']"
      todo-text="核心：4 个 Tab（基本信息/Key 列表/健康历史/测试历史）+ 脱敏展示 + 二次确认禁用/删除"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-models-detail', path: '/admin/models/:id' })
</script>
