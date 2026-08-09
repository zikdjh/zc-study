// ============================================================
// v-perm 指令：元素级权限控制（第 2 层前端部分）
// 用法：
//   <button v-perm="'model:service:create'">新增渠道</button>
//   <button v-perm:every="['model:service:read','model:service:test']">...</button>
//   <button v-perm:some="['model:service:create','model:service:update']">...</button>
//   <button v-perm="{ code: 'model:service:delete', fallback: '禁用' }">...</button>
// ============================================================
import type { Directive, DirectiveBinding } from 'vue'
import type { PermissionCode } from '~/types'

interface PermDirectiveValue {
  code?: PermissionCode | string
  codes?: PermissionCode[] | string[]
  mode?: 'every' | 'some'
  /** 无权限时的降级策略：hide=隐藏（默认），disable=禁用但显示 */
  fallback?: 'hide' | 'disable'
}

const setHidden = (el: HTMLElement, hidden: boolean) => {
  if (hidden) {
    // 保存原始 display，避免覆盖 inline 样式
    ;(el as HTMLElement & { __origDisplay?: string }).__origDisplay = el.style.display
    el.style.display = 'none'
  } else {
    const orig = (el as HTMLElement & { __origDisplay?: string }).__origDisplay
    if (orig !== undefined) {
      el.style.display = orig
    } else {
      el.style.display = ''
    }
  }
}

const setDisabled = (el: HTMLElement, disabled: boolean) => {
  if (disabled) {
    ;(el as HTMLElement & { __origDisabled?: boolean }).__origDisabled =
      (el as unknown as { disabled?: boolean }).disabled ?? false
    ;(el as unknown as { disabled: boolean }).disabled = true
    el.classList.add('is-disabled', 't-button--is-disabled')
    el.setAttribute('aria-disabled', 'true')
    el.style.pointerEvents = 'none'
    el.style.opacity = '0.5'
  } else {
    const orig = (el as HTMLElement & { __origDisabled?: boolean }).__origDisabled
    ;(el as unknown as { disabled: boolean }).disabled = !!orig
    if (!orig) {
      el.classList.remove('is-disabled', 't-button--is-disabled')
      el.removeAttribute('aria-disabled')
      el.style.pointerEvents = ''
      el.style.opacity = ''
    }
  }
}

const checkPerm = (binding: DirectiveBinding): boolean => {
  // 开发模式：禁用守卫，全部放行
  const runtimeConfig = useRuntimeConfig()
  if (runtimeConfig.public.devGuardDisabled) return true

  const { hasPerm, hasPerms } = usePermission()
  const raw = binding.value
  const arg = binding.arg as 'every' | 'some' | undefined

  // 写法 1：v-perm="'code'"  或  v-perm="code"
  if (typeof raw === 'string') {
    return hasPerm(raw)
  }

  // 写法 2：v-perm:every="['code1','code2']"
  if (Array.isArray(raw)) {
    return hasPerms(raw as PermissionCode[], arg ?? 'every')
  }

  // 写法 3：v-perm="{ code: 'x', fallback: 'disable' }"
  if (raw && typeof raw === 'object') {
    const obj = raw as PermDirectiveValue
    if (obj.code) return hasPerm(obj.code)
    if (obj.codes) return hasPerms(obj.codes as PermissionCode[], obj.mode ?? arg ?? 'every')
  }

  return true
}

const applyDirective = (el: HTMLElement, binding: DirectiveBinding) => {
  const ok = checkPerm(binding)
  if (ok) {
    setHidden(el, false)
    setDisabled(el, false)
    return
  }
  // 无权限：fallback 策略
  const raw = binding.value
  const fb =
    raw && typeof raw === 'object' && (raw as PermDirectiveValue).fallback
      ? (raw as PermDirectiveValue).fallback
      : 'hide'
  if (fb === 'disable') {
    setHidden(el, false)
    setDisabled(el, true)
  } else {
    setHidden(el, true)
  }
}

const vPerm: Directive<HTMLElement> = {
  mounted(el, binding) {
    applyDirective(el, binding)
  },
  updated(el, binding) {
    applyDirective(el, binding)
  },
}

// 插件注册
export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.directive('perm', vPerm)
})
