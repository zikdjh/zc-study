<template>
  <AdminLayout>
    <div class="dashboard-page">
      <!-- 顶部概览卡片 -->
      <t-row :gutter="[16, 16]">
        <t-col :xs="12" :sm="6" v-for="card in statCards" :key="card.key">
          <t-card bordered class="stat-card" :class="card.themeClass">
            <div class="stat-card-inner">
              <div class="stat-info">
                <div class="stat-label">{{ card.label }}</div>
                <div class="stat-value">{{ card.value }}</div>
                <div class="stat-trend" :class="card.trendClass">
                  <t-icon :name="card.trend >= 0 ? 'arrow-up' : 'arrow-down'" />
                  <span>{{ card.trend >= 0 ? '+' : '' }}{{ card.trend }}% 较昨日</span>
                </div>
              </div>
              <div class="stat-icon">
                <t-icon :name="card.icon" size="28px" />
              </div>
            </div>
          </t-card>
        </t-col>
      </t-row>

      <!-- 下方两列布局：图表 / 最近记录 -->
      <t-row :gutter="[16, 16]" class="dashboard-bottom">
        <t-col :xs="24" :sm="24" :md="14">
          <t-card bordered title="渠道健康趋势（最近 7 天）">
            <div class="chart-placeholder">
              <t-empty description="图表组件开发中" size="small" />
              <p class="chart-hint">A3 阶段接入 ECharts：成功率折线 + 失败数柱状</p>
            </div>
          </t-card>
        </t-col>

        <t-col :xs="24" :sm="12" :md="5">
          <t-card bordered title="Top5 失败渠道">
            <t-list>
              <t-list-item v-for="ch in topFailChannels" :key="ch.code">
                <t-list-item-meta :title="ch.name" :description="`${ch.code} · 连续失败 ${ch.failCount} 次`">
                  <template #avatar>
                    <HealthDot :status="ch.failCount >= 3 ? 'ERROR' : 'WARNING'" />
                  </template>
                  <template #action>
                    <t-button variant="text" size="small" theme="primary">详情</t-button>
                  </template>
                </t-list-item-meta>
              </t-list-item>
            </t-list>
          </t-card>
        </t-col>

        <t-col :xs="24" :sm="12" :md="5">
          <t-card bordered title="最近 5 条审计日志">
            <t-list size="small">
              <t-list-item v-for="log in recentAudits" :key="log.id">
                <t-list-item-meta
                  :title="log.title"
                  :description="`${log.time} · ${log.operator}`"
                />
              </t-list-item>
            </t-list>
          </t-card>
        </t-col>
      </t-row>
    </div>
  </AdminLayout>
</template>

<script setup lang="ts">
import AdminLayout from '~/components/admin/AdminLayout.vue'
import HealthDot from '~/components/common/HealthDot.vue'

definePageMeta({
  name: 'admin-dashboard',
  path: '/admin/dashboard',
})

interface StatCard {
  key: string
  label: string
  value: string | number
  trend: number
  trendClass: 'up' | 'down'
  icon: string
  themeClass: string
}

const statCards: StatCard[] = [
  {
    key: 'total',
    label: '渠道总数',
    value: 12,
    trend: 8.3,
    trendClass: 'up',
    icon: 'link',
    themeClass: 'theme-indigo',
  },
  {
    key: 'healthy',
    label: '正常运行',
    value: 10,
    trend: -2.1,
    trendClass: 'down',
    icon: 'check-circle-filled',
    themeClass: 'theme-green',
  },
  {
    key: 'warning',
    label: '告警中',
    value: 1,
    trend: 100,
    trendClass: 'up',
    icon: 'error-circle-filled',
    themeClass: 'theme-amber',
  },
  {
    key: 'banned',
    label: '已禁用',
    value: 1,
    trend: 0,
    trendClass: 'up',
    icon: 'close-circle-filled',
    themeClass: 'theme-red',
  },
]

const topFailChannels = [
  { code: 'glm-4', name: '智谱 GLM-4', failCount: 4 },
  { code: 'qwen-turbo', name: '通义 Qwen-Turbo', failCount: 2 },
  { code: 'deepseek-v3', name: 'DeepSeek-V3', failCount: 2 },
]

const recentAudits = [
  { id: 1, title: '新增渠道「Moonshot-Kimi」', time: '2 分钟前', operator: '超级管理员' },
  { id: 2, title: '删除 Key sk-****a8c3', time: '20 分钟前', operator: '运营管理员' },
  { id: 3, title: '禁用渠道「旧版通义」', time: '1 小时前', operator: '超级管理员' },
  { id: 4, title: '更新角色：user@demo.com → ADMIN', time: '3 小时前', operator: '超级管理员' },
  { id: 5, title: '批量测试：8 渠道 T1~T5', time: '昨天 18:32', operator: '运营管理员' },
]
</script>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stat-card {
  border-radius: 12px;
}

.stat-card.theme-indigo :deep(.stat-icon) {
  background: linear-gradient(135deg, #eef2ff, #e0e7ff);
  color: #6366f1;
}

.stat-card.theme-green :deep(.stat-icon) {
  background: linear-gradient(135deg, #ecfdf5, #d1fae5);
  color: #10b981;
}

.stat-card.theme-amber :deep(.stat-icon) {
  background: linear-gradient(135deg, #fffbeb, #fef3c7);
  color: #f59e0b;
}

.stat-card.theme-red :deep(.stat-icon) {
  background: linear-gradient(135deg, #fef2f2, #fee2e2);
  color: #ef4444;
}

.stat-card-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-label {
  font-size: 13px;
  color: #64748b;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.2;
}

.stat-trend {
  font-size: 12px;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.stat-trend.up {
  color: #10b981;
}

.stat-trend.down {
  color: #ef4444;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.dashboard-bottom {
  margin-top: 0;
}

.chart-placeholder {
  min-height: 300px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.chart-hint {
  margin: 0;
  font-size: 12px;
  color: #94a3b8;
}
</style>
