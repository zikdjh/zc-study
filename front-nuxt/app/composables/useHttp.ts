// ============================================================
// useHttp：Axios 封装 + 拦截器 + 错误自诊断
// ============================================================
import axios from 'axios'
import type { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios'
import type { ApiResponse, ErrorType } from '~/types'

let instance: AxiosInstance | null = null

/**
 * 获取单例 Axios 实例（客户端用）
 * - SSR 端使用 $fetch / useFetch 更好
 */
export function useHttp() {
  const runtimeConfig = useRuntimeConfig()
  const userStore = useUserStore()
  const { diagnose, inferErrorType } = useErrorDiagnosis()

  if (!instance && import.meta.client) {
    instance = axios.create({
      baseURL: runtimeConfig.public.apiBase,
      timeout: 30_000,
      headers: {
        'Content-Type': 'application/json',
      },
    })

    // ---------------- 请求拦截器 ----------------
    instance.interceptors.request.use(
      (config) => {
        // 注入 JWT Token
        const token = userStore.token
        if (token) {
          config.headers.Authorization = `Bearer ${token}`
        }
        // 注入 Trace-Id（用于问题追溯）
        if (!config.headers['X-Trace-Id']) {
          config.headers['X-Trace-Id'] = generateTraceId()
        }
        return config
      },
      (error) => {
        return Promise.reject(error)
      },
    )

    // ---------------- 响应拦截器 ----------------
    instance.interceptors.response.use(
      (response: AxiosResponse<ApiResponse>) => {
        const body = response.data
        // 业务层成功：code === 0 或 code === 200
        if (!body || body.code === 0 || body.code === 200) {
          return body as unknown as AxiosResponse
        }
        // 业务层错误
        const errorType: ErrorType = inferErrorType(
          response.status,
          String((body as unknown as { errorType?: string }).errorType ?? ''),
          body.message,
        )
        const info = diagnose(errorType)

        // 401 统一退出登录（开发模式：保留 Mock 登录态，避免反复掉线）
        if (errorType === 'AUTH_EXPIRED' && !runtimeConfig.public.devGuardDisabled) {
          userStore.clearLogin()
          usePermissionStore().clear()
        }

        const err = new Error(body.message || info.title) as Error & {
          errorType?: ErrorType
          diagnosis?: ReturnType<typeof diagnose>
          responseBody?: ApiResponse
        }
        err.errorType = errorType
        err.diagnosis = info
        err.responseBody = body
        return Promise.reject(err)
      },
      (error) => {
        const status = error.response?.status ?? 0
        const msg = error.message ?? ''
        const errorType: ErrorType = inferErrorType(status, '', msg)
        const info = diagnose(errorType)

        // 401 统一退出登录（开发模式：保留 Mock 登录态）
        if (errorType === 'AUTH_EXPIRED' && !runtimeConfig.public.devGuardDisabled) {
          userStore.clearLogin()
          usePermissionStore().clear()
        }

        const err = new Error(info.title) as Error & {
          errorType?: ErrorType
          diagnosis?: ReturnType<typeof diagnose>
          responseBody?: unknown
        }
        err.errorType = errorType
        err.diagnosis = info
        err.responseBody = error.response?.data
        return Promise.reject(err)
      },
    )
  }

  /**
   * GET 请求
   */
  const get = async <T = unknown>(
    url: string,
    params?: Record<string, unknown>,
    config?: AxiosRequestConfig,
  ): Promise<T> => {
    if (!instance) throw new Error('useHttp is client-only')
    const res = await instance.get<ApiResponse<T>>(url, { ...config, params })
    // The response interceptor returns the business envelope itself.
    return (res.data as unknown as T)
  }

  /**
   * POST 请求
   */
  const post = async <T = unknown>(
    url: string,
    data?: unknown,
    config?: AxiosRequestConfig,
  ): Promise<T> => {
    if (!instance) throw new Error('useHttp is client-only')
    const res = await instance.post<ApiResponse<T>>(url, data, config)
    return (res.data as unknown as T)
  }

  /**
   * PUT 请求
   */
  const put = async <T = unknown>(
    url: string,
    data?: unknown,
    config?: AxiosRequestConfig,
  ): Promise<T> => {
    if (!instance) throw new Error('useHttp is client-only')
    const res = await instance.put<ApiResponse<T>>(url, data, config)
    return (res.data as unknown as T)
  }

  /**
   * DELETE 请求
   */
  const del = async <T = unknown>(
    url: string,
    config?: AxiosRequestConfig,
  ): Promise<T> => {
    if (!instance) throw new Error('useHttp is client-only')
    const res = await instance.delete<ApiResponse<T>>(url, config)
    return (res.data as unknown as T)
  }

  /**
   * 管理端 API 辅助：自动拼接 /admin/v1 前缀
   */
  const adminApi = {
    get: <T = unknown>(url: string, params?: Record<string, unknown>, config?: AxiosRequestConfig) =>
      get<T>(`${runtimeConfig.public.adminApiPrefix}${url}`, params, config),
    post: <T = unknown>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
      post<T>(`${runtimeConfig.public.adminApiPrefix}${url}`, data, config),
    put: <T = unknown>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
      put<T>(`${runtimeConfig.public.adminApiPrefix}${url}`, data, config),
    delete: <T = unknown>(url: string, config?: AxiosRequestConfig) =>
      del<T>(`${runtimeConfig.public.adminApiPrefix}${url}`, config),
  }

  return {
    instance: instance!,
    get,
    post,
    put,
    delete: del,
    adminApi,
  }
}

// ---------------- 工具 ----------------
function generateTraceId(): string {
  const hex = '0123456789abcdef'
  let s = 'trace-'
  for (let i = 0; i < 16; i++) {
    s += hex[Math.floor(Math.random() * 16)]
  }
  return s
}
