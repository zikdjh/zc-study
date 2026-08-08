// ============================================================
// useDesensitize：Key 脱敏 + 空值不修改检测
// ============================================================

/**
 * Key 脱敏与比较工具
 * 规则：
 * - 展示：显示前 3 位 + **** + 后 4 位（最短的话只显示 ****）
 * - 提交：如果输入值匹配脱敏格式（包含 ****），则视为「不修改」，后端忽略
 */
export function useDesensitize() {
  /**
   * 对 API Key 进行脱敏展示
   * 例：sk-abcdefghijklmnop1234 -> sk-****1234
   */
  const maskKey = (key: string | null | undefined): string => {
    if (!key) return ''
    if (key.length <= 7) return '****'
    const prefix = key.slice(0, 3)
    const suffix = key.slice(-4)
    return `${prefix}****${suffix}`
  }

  /**
   * 对邮箱进行脱敏
   * 例：admin@example.com -> a****@example.com
   */
  const maskEmail = (email: string | null | undefined): string => {
    if (!email) return ''
    const [name, domain] = email.split('@')
    if (!name || !domain) return email
    const first = name[0] ?? ''
    return `${first}****@${domain}`
  }

  /**
   * 对手机号进行脱敏
   * 例：13800138000 -> 138****8000
   */
  const maskPhone = (phone: string | null | undefined): string => {
    if (!phone) return ''
    if (phone.length < 7) return '****'
    const prefix = phone.slice(0, 3)
    const suffix = phone.slice(-4)
    return `${prefix}****${suffix}`
  }

  /**
   * 判断输入值是否为「未修改」状态
   * 即：输入框仍然显示脱敏格式（包含 ****），用户未手动修改
   * 场景：渠道编辑页的 api_keys 字段，提交空值/脱敏值 = 不修改
   */
  const isUnchanged = (input: string | null | undefined): boolean => {
    if (!input) return true
    // 如果包含 ****，认为用户未手动修改
    return input.includes('****')
  }

  /**
   * 判断多行 Key 输入中哪些行是未修改的
   * @returns [unchangedIndex[], newKeys[]]
   */
  const splitMultilineKeys = (
    input: string | null | undefined,
  ): [number[], string[]] => {
    if (!input) return [[], []]
    const lines = input
      .split('\n')
      .map((s) => s.trim())
      .filter((s) => s.length > 0)

    const unchanged: number[] = []
    const fresh: string[] = []
    lines.forEach((line, idx) => {
      if (line.includes('****')) unchanged.push(idx)
      else fresh.push(line)
    })
    return [unchanged, fresh]
  }

  /**
   * 判断是否为有效 Key 格式（简单校验：长度≥8，无空格）
   */
  const isValidKey = (key: string): boolean => {
    if (!key) return false
    if (/\s/.test(key)) return false
    return key.length >= 8
  }

  return {
    maskKey,
    maskEmail,
    maskPhone,
    isUnchanged,
    splitMultilineKeys,
    isValidKey,
  }
}
