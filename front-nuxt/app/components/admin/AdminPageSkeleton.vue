<template>
  <div class="page-skeleton">
    <div class="page-header">
      <div class="page-header-left">
        <h2 class="page-title">{{ title }}</h2>
        <p v-if="description" class="page-desc">{{ description }}</p>
      </div>
      <div class="page-header-right">
        <slot name="actions" />
      </div>
    </div>

    <div class="page-content">
      <!-- 使用默认 slot 插入页面主体 -->
      <slot>
        <!-- 骨架占位：开发中提示 -->
        <t-card bordered class="dev-placeholder-card">
          <div class="dev-placeholder">
            <div class="dev-icon">
              <t-icon name="tools" size="48px" />
            </div>
            <h3>{{ title }} 页面开发中</h3>
            <p>
              路由：<code>{{ route.path }}</code>
            </p>
            <p v-if="todoText">{{ todoText }}</p>
            <div class="dev-tag-row">
              <t-tag v-for="tag in (tags || [])" :key="tag" variant="outline" theme="primary">
                {{ tag }}
              </t-tag>
            </div>
          </div>
        </t-card>
      </slot>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  title: string
  description?: string
  tags?: string[]
  todoText?: string
}
withDefaults(defineProps<Props>(), {
  tags: () => [],
})

const route = useRoute()
</script>

<style scoped>
.page-skeleton {
  width: 100%;
  min-height: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 4px 2px;
}

.page-header-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.4;
}

.page-desc {
  margin: 0;
  font-size: 13px;
  color: #64748b;
}

.dev-placeholder-card {
  min-height: 420px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.dev-placeholder {
  text-align: center;
  padding: 32px 24px;
  max-width: 520px;
}

.dev-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 96px;
  height: 96px;
  border-radius: 50%;
  background: linear-gradient(135deg, #eef2ff, #e0e7ff);
  color: #6366f1;
  margin-bottom: 20px;
}

.dev-placeholder h3 {
  margin: 0 0 12px;
  font-size: 20px;
  font-weight: 700;
  color: #1e293b;
}

.dev-placeholder p {
  margin: 6px 0;
  font-size: 13px;
  color: #64748b;
}

.dev-placeholder code {
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
  color: #475569;
  font-family: 'JetBrains Mono', monospace;
}

.dev-tag-row {
  margin-top: 16px;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
}
</style>
