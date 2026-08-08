<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="交叉验证设置"
      description="引擎数量阈值(≥2)、余弦相似度阈值(0.92)、不一致时追加引擎、权重投票、Tag 路由偏好"
      :tags="['CrossValidateSettings', 'A5 阶段']"
      todo-text="核心：参数表单 + 实时校验（阈值范围）+ 防幻觉效果说明"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-search-settings', path: '/admin/search/settings' })
</script>
