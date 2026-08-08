// ============================================================
// useErrorDiagnosis：错误自诊断（8 类错误 -> 排障建议卡片）
// ============================================================
import type { ErrorDiagnosis, ErrorType } from '~/types'

const DIAGNOSIS_MAP: Record<ErrorType, Omit<ErrorDiagnosis, 'type'>> = {
  NETWORK_ERROR: {
    title: '网络连接异常',
    description: '无法连接到后端服务，请检查网络连通性。',
    suggestions: [
      '检查本地网络是否正常（尝试访问其他网站）',
      '确认后端服务是否已启动（默认端口 8080）',
      '检查防火墙或代理是否拦截了请求',
      '查看 API_BASE 环境变量配置是否正确',
    ],
    severity: 'error',
  },

  AUTH_EXPIRED: {
    title: '登录状态已过期',
    description: '当前会话已失效，请重新登录以获取访问权限。',
    suggestions: [
      '点击右上角「退出登录」后重新登录',
      '如果频繁出现此问题，请检查 Token 过期时间配置',
      '清除浏览器 Cookie 后重试',
    ],
    severity: 'warning',
  },

  PERMISSION_DENIED: {
    title: '无访问权限',
    description: '当前账号不具备执行该操作的权限。',
    suggestions: [
      '确认你的角色是否为 ADMIN 或 SUPER_ADMIN',
      '联系超级管理员为你分配对应的权限码',
      '如果是页面 403，确认路由守卫已通过角色校验',
    ],
    severity: 'error',
  },

  KEY_INVALID: {
    title: 'API Key 无效或已被禁用',
    description: '该渠道的 API Key 可能已被删除、禁用，或本身无效。',
    suggestions: [
      '前往「模型接入」→ 渠道详情 → Key 列表检查 Key 状态',
      '重新粘贴有效的 API Key（注意首尾无空格）',
      '如果是 OpenAI 兼容协议，确认 Key 格式正确（sk- 开头）',
      '触发「一键测试」查看鉴权测试结果',
    ],
    severity: 'error',
  },

  RATE_LIMIT: {
    title: '请求频率超出限制',
    description: '该渠道返回了限流响应（HTTP 429），请稍后重试或切换 Key 策略。',
    suggestions: [
      '等待 1–2 分钟后重试（多数限流为时间窗口）',
      '追加更多 API Key 并将策略改为 POLLING（轮询分散压力）',
      '调整该渠道的 timeout_ms 参数',
      '排查是否有异常的高频请求来源',
    ],
    severity: 'warning',
  },

  CHANNEL_DOWN: {
    title: '渠道已故障，自动切换备用',
    description: '该渠道连续 3 次健康检测失败，已被 ChannelBanService 自动禁用。',
    suggestions: [
      '前往「健康监控」查看最近 5 次失败详情（HTTP 状态、响应体）',
      '确认上游服务商是否有公告或服务中断',
      '问题修复后可在健康详情页点击「手动恢复」',
      '系统已自动启用同分组的备用渠道，不影响业务可用性',
    ],
    severity: 'warning',
  },

  PROTOCOL_MISMATCH: {
    title: '协议配置不匹配',
    description: '请求协议与渠道实际协议不一致，或模型映射配置有误。',
    suggestions: [
      '核对渠道的 protocol 字段（OPENAI / ANTHROPIC / GEMINI / QWEN / GLM / OLLAMA）',
      '核对 base_url 是否与该协议要求的路径匹配（例如 OpenAI 需以 /v1 结尾）',
      '检查 model_mapping：入口模型名 -> 上游实际模型名 是否配置正确',
      '使用「协议兼容测试（T4）」查看详细日志',
    ],
    severity: 'warning',
  },

  UPSTREAM_UNKNOWN: {
    title: '上游服务未知错误',
    description: '上游服务返回了非预期的错误，请查看渠道健康日志。',
    suggestions: [
      '前往「健康监控」→ 渠道详情 → 失败请求展开查看 Headers / Body 前 2KB',
      '如果是 5xx：上游服务内部错误，稍后重试或联系服务商',
      '如果是 4xx 非鉴权/限流：检查参数格式是否符合上游文档',
      '拷贝 traceId 发给后端工程师查看服务端完整日志',
    ],
    severity: 'error',
  },
}

/**
 * 错误码 -> 排障建议
 */
export function useErrorDiagnosis() {
  /**
   * 根据错误类型获取诊断信息
   */
  const diagnose = (type: ErrorType | string): ErrorDiagnosis => {
    const key = type as ErrorType
    const info = DIAGNOSIS_MAP[key] ?? DIAGNOSIS_MAP.UPSTREAM_UNKNOWN
    return { type: key, ...info }
  }

  /**
   * 根据 HTTP 状态码 + 后端 error_type 字段推断错误类型
   */
  const inferErrorType = (
    httpStatus: number,
    backendErrorType?: string,
    errorMessage?: string,
  ): ErrorType => {
    // 1. 后端显式给出 error_type 优先采信
    if (backendErrorType && DIAGNOSIS_MAP[backendErrorType as ErrorType]) {
      return backendErrorType as ErrorType
    }

    // 2. 结合 HTTP 状态码 + 错误信息推断
    const msg = errorMessage?.toLowerCase() ?? ''

    if (httpStatus === 0 || !httpStatus) return 'NETWORK_ERROR'
    if (httpStatus === 401 || msg.includes('expired') || msg.includes('unauthorized')) {
      return 'AUTH_EXPIRED'
    }
    if (httpStatus === 403 || msg.includes('forbidden') || msg.includes('权限')) {
      return 'PERMISSION_DENIED'
    }
    if (httpStatus === 429 || msg.includes('rate limit') || msg.includes('限流')) {
      return 'RATE_LIMIT'
    }
    if (
      (httpStatus === 401 && msg.includes('invalid')) ||
      msg.includes('invalid key') ||
      msg.includes('key失效') ||
      msg.includes('key被禁用')
    ) {
      return 'KEY_INVALID'
    }
    if (httpStatus === 502 || httpStatus === 503 || httpStatus === 504 || msg.includes('ban')) {
      return 'CHANNEL_DOWN'
    }
    if (
      msg.includes('protocol') ||
      msg.includes('不支持的协议') ||
      msg.includes('模型映射') ||
      msg.includes('model not found')
    ) {
      return 'PROTOCOL_MISMATCH'
    }
    return 'UPSTREAM_UNKNOWN'
  }

  /**
   * 获取所有诊断类型清单（用于帮助页）
   */
  const getAllDiagnoses = (): ErrorDiagnosis[] => {
    return Object.entries(DIAGNOSIS_MAP).map(([type, info]) => ({ type, ...info }))
  }

  return {
    diagnose,
    inferErrorType,
    getAllDiagnoses,
  }
}
