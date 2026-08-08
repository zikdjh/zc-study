<template>
  <div class="health-dot" :class="`is-${status.toLowerCase()}`">
    <span class="dot" />
    <span v-if="showLabel" class="label">{{ labelText }}</span>
  </div>
</template>

<script setup lang="ts">
import type { HealthStatus } from '~/types'

interface Props {
  status: HealthStatus
  showLabel?: boolean
}
const props = withDefaults(defineProps<Props>(), {
  showLabel: false,
})

const labelText = computed<string>(() => {
  const map: Record<HealthStatus, string> = {
    HEALTHY: '正常',
    WARNING: '告警',
    ERROR: '异常',
    UNKNOWN: '未知',
  }
  return map[props.status] ?? '未知'
})
</script>

<style scoped>
.health-dot {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  line-height: 1;
}

.dot {
  position: relative;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #cbd5e1;
}

.dot::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  opacity: 0;
}

.is-healthy .dot {
  background: #10b981;
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
}

.is-warning .dot {
  background: #f59e0b;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.15);
  animation: pulse 1.5s ease-in-out infinite;
}

.is-error .dot {
  background: #ef4444;
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.15);
  animation: pulse 1s ease-in-out infinite;
}

.is-unknown .dot {
  background: #94a3b8;
  box-shadow: 0 0 0 3px rgba(148, 163, 184, 0.15);
}

.label {
  color: #475569;
}

.is-warning .label {
  color: #b45309;
}

.is-error .label {
  color: #b91c1c;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.6;
    transform: scale(1.15);
  }
}
</style>
