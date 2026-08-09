<template>
  <!-- 组件级守卫（无权限时渲染 fallback slot 或不渲染） -->
  <template v-if="checkPerm">
    <slot />
  </template>
  <template v-else>
    <!-- 无权限降级展示 -->
    <slot v-if="$slots.fallback" name="fallback" />
    <span v-else-if="showPlaceholder" class="perm-placeholder" title="无权限访问">
      <t-icon name="lock-off" />
      <span>无权限</span>
    </span>
  </template>
</template>

<script setup lang="ts">
/**
 * PermissionGuard：路由/元素级权限守卫组件
 *
 * 作为 `v-perm` 指令的组件化替代（用于 template 结构更清晰的场景），
 * 也可包裹整个页面 section。
 *
 * 注意：前端权限仅为体验优化，后端 @PreAuthorize 为唯一可信源。
 *
 * 用法：
 *   <PermissionGuard code="model:service:create">
 *     <t-button @click="add">新增渠道</t-button>
 *   </PermissionGuard>
 *
 *   <PermissionGuard
 *     :codes="['model:service:read','model:service:delete']"
 *     mode="some"
 *     show-placeholder
 *     fallback="hide"
 *   >
 *     <div>...</div>
 *     <template #fallback><span>无权限，请联系管理员</span></template>
 *   </PermissionGuard>
 */
import type { PermissionCode } from '~/types'

interface Props {
  /** 单个权限码（与 codes 二选一） */
  code?: PermissionCode | string
  /** 多个权限码 */
  codes?: PermissionCode[] | string[]
  /** 多权限校验模式：every=全部满足，some=任一满足 */
  mode?: 'every' | 'some'
  /** 无权限时是否显示「无权限」占位提示 */
  showPlaceholder?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  mode: 'every',
  showPlaceholder: false,
})

const { hasPerm, hasPerms } = usePermission()

const checkPerm = computed<boolean>(() => {
  // 开发模式：禁用守卫，全部放行
  const runtimeConfig = useRuntimeConfig()
  if (runtimeConfig.public.devGuardDisabled) return true

  if (props.code) return hasPerm(props.code)
  if (props.codes && props.codes.length > 0) {
    return hasPerms(props.codes as PermissionCode[], props.mode)
  }
  // 未配置任何权限码 -> 默认放行（用作外层布局时）
  return true
})
</script>

<style scoped>
.perm-placeholder {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 6px;
  background: #f8fafc;
  color: #94a3b8;
  font-size: 12px;
  cursor: not-allowed;
}
</style>
