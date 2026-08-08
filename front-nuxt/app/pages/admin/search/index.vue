<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="搜索引擎配置"
      description="4 引擎卡片：AnySearch(主) / Bocha / Doubao / Tavily，启用开关 + AK/SK 加密 + 测试按钮"
      :tags="['AGENT_DIRECTED', '交叉验证', 'A5 阶段']"
      todo-text="核心：SearchEngineCard × 4 + AGENT_DIRECTED 说明 + 单引擎测试按钮"
    />
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-search-engines', path: '/admin/search' })
</script>
