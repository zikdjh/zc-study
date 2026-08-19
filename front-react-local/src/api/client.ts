import axios from 'axios'

export type ApiResponse<T> = {
  code: string | number
  message: string
  data: T
  timestamp: string
}

export type HealthPayload = {
  status: 'ok' | 'degraded' | 'down'
  version?: string
}

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 8000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export async function checkHealth(): Promise<HealthPayload> {
  const response = await apiClient.get<ApiResponse<HealthPayload>>('/health')
  return response.data.data
}

export default apiClient
