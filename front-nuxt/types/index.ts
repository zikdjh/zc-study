// ============================================================
// 全局类型定义
// ============================================================

// ------------------------------
// 用户相关
// ------------------------------
export type UserRole = 'SUPER_ADMIN' | 'ADMIN' | 'STUDENT'

export interface UserInfo {
  id: number
  userId: string
  userName: string
  userEmail: string
  userRole: UserRole
  avatarUrl?: string
  status: 'ENABLED' | 'DISABLED'
  createdAt: string
}

// ------------------------------
// 权限码（14 个三段式权限码）
// 格式：{模块}:{资源}:{动作}
// ------------------------------
export type PermissionCode =
  // 模型服务模块 (model)
  | 'model:service:read'
  | 'model:service:create'
  | 'model:service:update'
  | 'model:service:delete'
  | 'model:service:test'
  // Key 管理模块 (key)
  | 'key:manage:read'
  | 'key:manage:create'
  | 'key:manage:delete'
  // 健康监控模块 (health)
  | 'health:channel:read'
  | 'health:channel:recover'
  // 系统管理模块 (system)
  | 'system:user:read'
  | 'system:user:role'
  | 'system:audit:read'
  // 搜索网关模块 (search)
  | 'search:config:update'

// ------------------------------
// 模型服务相关
// ------------------------------
export type ProtocolType = 'OPENAI' | 'ANTHROPIC' | 'GEMINI' | 'QWEN' | 'GLM' | 'OLLAMA'
export type ServiceGroup = 'LLM_CHAT' | 'LLM_EMBEDDING' | 'LLM_IMAGE' | 'SEARCH' | 'RERANK'
export type PriorityLevel = 'P0' | 'P1' | 'P2' | 'P3'
export type ServiceStatus = 'ENABLED' | 'DISABLED_MANUAL' | 'DISABLED_AUTO'
export type KeyStrategy = 'RANDOM' | 'POLLING'

export interface ModelService {
  id: number
  serviceCode: string
  serviceName: string
  protocol: ProtocolType
  baseUrl: string
  serviceGroup: ServiceGroup
  priority: PriorityLevel
  weight: number
  modelMapping: Record<string, string>
  timeoutMs: number
  autoBan: boolean
  keyStrategy: KeyStrategy
  affinityTtl: number
  status: ServiceStatus
  keyCount: number
  createdAt: string
  updatedAt: string
}

// ------------------------------
// 渠道健康相关
// ------------------------------
export type HealthStatus = 'HEALTHY' | 'WARNING' | 'ERROR' | 'UNKNOWN'

export interface ChannelHealth {
  id: number
  serviceCode: string
  checkTime: string
  durationMs: number
  httpStatus: number
  success: boolean
  errorType?: ErrorType
  errorMessage?: string
  requestHeaders?: string
  requestBody?: string
  responseHeaders?: string
  responseBody?: string
}

// ------------------------------
// 错误类型（8 类管理端错误）
// ------------------------------
export type ErrorType =
  | 'NETWORK_ERROR'
  | 'AUTH_EXPIRED'
  | 'PERMISSION_DENIED'
  | 'KEY_INVALID'
  | 'RATE_LIMIT'
  | 'CHANNEL_DOWN'
  | 'PROTOCOL_MISMATCH'
  | 'UPSTREAM_UNKNOWN'

export interface ErrorDiagnosis {
  type: ErrorType
  title: string
  description: string
  suggestions: string[]
  severity: 'info' | 'warning' | 'error'
}

// ------------------------------
// 测试相关
// ------------------------------
export type TestType = 'CONNECTIVITY' | 'AUTH' | 'MODEL_AVAILABILITY' | 'PROTOCOL_COMPAT' | 'MULTI_KEY'
export type TestResult = 'PENDING' | 'RUNNING' | 'PASS' | 'FAIL' | 'SKIPPED'

export interface TestTask {
  taskId: string
  serviceCode: string
  testType: TestType
  status: TestResult
  result?: Record<string, unknown>
  errorMessage?: string
  durationMs?: number
  operator?: string
  createdAt: string
  finishedAt?: string
}

// ------------------------------
// 审计日志相关
// ------------------------------
export type AuditOperationType = 'CREATE' | 'UPDATE' | 'DELETE' | 'QUERY' | 'EXPORT' | 'ENABLE' | 'DISABLE'
export type AuditTargetType =
  | 'MODEL_SERVICE'
  | 'MODEL_KEY'
  | 'USER'
  | 'ROLE_PERMISSION'
  | 'SEARCH_CONFIG'
  | 'SYSTEM_CONFIG'

export interface AuditLog {
  id: number
  logId: string
  operatorId: string
  operatorName: string
  operationType: AuditOperationType
  targetType: AuditTargetType
  targetId?: string
  beforeSnapshot?: Record<string, unknown>
  afterSnapshot?: Record<string, unknown>
  ipAddress: string
  userAgent: string
  success: boolean
  errorMessage?: string
  createdAt: string
}

// ------------------------------
// 通用 API 响应
// ------------------------------
export interface ApiResponse<T = unknown> {
  code: number
  message: string
  data?: T
  traceId?: string
  timestamp: string
}

export interface PageResponse<T> {
  list: T[]
  total: number
  pageNum: number
  pageSize: number
}

// ------------------------------
// 菜单配置
// ------------------------------
export interface AdminMenuItem {
  key: string
  title: string
  icon?: string
  path?: string
  permission?: PermissionCode
  children?: AdminMenuItem[]
  badge?: number | string
  divider?: boolean
}
