import apiClient, { type ApiResponse } from './client'
import type { LlmProtocol, ModelCategory, OpenAiApiFormat } from '../features/service-config/catalog'

export type ModelConfiguration = {
  id: string
  name: string
  category: ModelCategory
  adapterId: string
  protocol?: LlmProtocol | null
  apiFormat?: OpenAiApiFormat | null
  contextWindow?: number | null
  compressionContextWindow?: number | null
  maxDimension?: number | null
  supportsImages: boolean
  baseUrl: string
  modelId: string
  enabled: boolean
  keyConfigured: boolean
  apiKeyMasked?: string | null
  createdAt: string
  updatedAt: string
}

export type ModelConfigurationInput = {
  name: string
  category: ModelCategory
  adapterId: string
  protocol?: LlmProtocol
  apiFormat?: OpenAiApiFormat
  contextWindow?: number
  compressionContextWindow?: number
  maxDimension?: number
  supportsImages?: boolean
  baseUrl: string
  modelId: string
  apiKey?: string
  enabled: boolean
}

export async function listModelConfigurations(): Promise<ModelConfiguration[]> {
  const response = await apiClient.get<ApiResponse<ModelConfiguration[]>>('/model-configurations')
  return response.data.data
}

export async function saveModelConfiguration(
  payload: ModelConfigurationInput,
  configurationId?: string,
): Promise<ModelConfiguration> {
  const response = configurationId
    ? await apiClient.put<ApiResponse<ModelConfiguration>>(`/model-configurations/${encodeURIComponent(configurationId)}`, payload)
    : await apiClient.post<ApiResponse<ModelConfiguration>>('/model-configurations', payload)
  return response.data.data
}

export async function deleteModelConfiguration(configurationId: string): Promise<void> {
  await apiClient.delete<ApiResponse<boolean>>(`/model-configurations/${encodeURIComponent(configurationId)}`)
}

export type ModelTestResult = {
  ok: boolean
  message: string
  status?: number
  preview?: string
  detail?: string
}

export async function testModelConfiguration(configurationId: string): Promise<ModelTestResult> {
  const response = await apiClient.post<ApiResponse<ModelTestResult>>(
    `/model-configurations/${encodeURIComponent(configurationId)}/test`,
    {},
  )
  return response.data.data
}
