<template>
  <AdminLayout>
    <AdminPageSkeleton
      title="新增渠道"
      description="接入一个新的模型服务渠道（OpenAI/Anthropic/Gemini/Qwen/GLM/Ollama）"
      :tags="['FR-6.1', 'AES-256-GCM 加密', 'A1 阶段']"
      todo-text="核心：ModelServiceForm 组件（协议联动校验、脱敏 Key 输入、模型映射 JSON Editor）"
    >
    </AdminPageSkeleton>
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import AdminPageSkeleton from '~/components/admin/AdminPageSkeleton.vue'

definePageMeta({ name: 'admin-models-new', path: '/admin/models/new' })
</script>
