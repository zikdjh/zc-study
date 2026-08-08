// ============================================================
// usePermission：权限校验 composable
// ============================================================
import type { PermissionCode } from '~/types'

/**
 * 权限校验组合式函数
 * 前端校验仅为体验优化，后端 @PreAuthorize 为唯一可信源
 */
export function usePermission() {
  const permissionStore = usePermissionStore()

  /**
   * 校验单项权限
   */
  const hasPerm = (code: PermissionCode | string): boolean => {
    return permissionStore.hasPerm(code)
  }

  /**
   * 校验多项权限
   * @param mode every=全部满足，some=满足任意
   */
  const hasPerms = (
    codes: PermissionCode[],
    mode: 'every' | 'some' = 'every',
  ): boolean => {
    return permissionStore.hasPerms(codes, mode)
  }

  /**
   * 过滤菜单（按权限）
   */
  const filterMenu = <T extends { permission?: PermissionCode; children?: T[] }>(
    items: T[],
  ): T[] => {
    return permissionStore.filterMenu(items)
  }

  return {
    hasPerm,
    hasPerms,
    filterMenu,
  }
}
