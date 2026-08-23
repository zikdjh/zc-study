import apiClient, { type ApiResponse } from './client'

export type SiliconFlowSetting = {
  keyConfigured: boolean
  apiKeyMasked?: string | null
}

export async function getSiliconFlowSetting(): Promise<SiliconFlowSetting> {
  const response = await apiClient.get<ApiResponse<SiliconFlowSetting>>('/system-settings/siliconflow')
  return response.data.data
}

export async function saveSiliconFlowSetting(apiKey: string): Promise<SiliconFlowSetting> {
  const response = await apiClient.put<ApiResponse<SiliconFlowSetting>>('/system-settings/siliconflow', { api_key: apiKey })
  return response.data.data
}

export type SearchKeyConfiguration = {
  id: string
  label: string
  masked: string
  enabled: boolean
}

export type SearchProviderConfiguration = {
  code: string
  enabled: boolean
  serviceType?: string | null
  keys: SearchKeyConfiguration[]
}

export type SearchTestResult = {
  type: 'search_result'
  resultKind: 'article' | 'image' | 'video'
  title: string
  url?: string | null
  sourceUrl?: string | null
  thumbnailUrl?: string | null
  sourceName?: string | null
  snippet?: string | null
  publishedAt?: string | null
}

export type SearchTestResponse = {
  provider: string
  serviceType?: string | null
  query: string
  ok: boolean
  status: number
  durationMs: number
  total: number
  results: SearchTestResult[]
}

export async function getSearchConfiguration(): Promise<SearchProviderConfiguration[]> {
  const response = await apiClient.get<ApiResponse<{ providers: SearchProviderConfiguration[] }>>('/system-settings/search')
  return response.data.data.providers
}

export async function setSearchProviderEnabled(code: string, enabled: boolean): Promise<SearchProviderConfiguration> {
  const response = await apiClient.patch<ApiResponse<SearchProviderConfiguration>>(`/system-settings/search/${encodeURIComponent(code)}`, { enabled })
  return response.data.data
}

export async function addSearchProviderKey(code: string, label: string, apiKey: string): Promise<SearchProviderConfiguration> {
  const response = await apiClient.post<ApiResponse<SearchProviderConfiguration>>(`/system-settings/search/${encodeURIComponent(code)}/keys`, { label, api_key: apiKey })
  return response.data.data
}

export async function removeSearchProviderKey(code: string, keyId: string): Promise<SearchProviderConfiguration> {
  const response = await apiClient.delete<ApiResponse<SearchProviderConfiguration>>(`/system-settings/search/${encodeURIComponent(code)}/keys/${encodeURIComponent(keyId)}`)
  return response.data.data
}

export async function setSearchProviderKeyEnabled(code: string, keyId: string, enabled: boolean): Promise<SearchProviderConfiguration> {
  const response = await apiClient.patch<ApiResponse<SearchProviderConfiguration>>(`/system-settings/search/${encodeURIComponent(code)}/keys/${encodeURIComponent(keyId)}`, { enabled })
  return response.data.data
}

export async function testSearchProvider(
  code: string,
  query: string,
  serviceType?: string,
  imageBase64?: string,
): Promise<SearchTestResponse> {
  const response = await apiClient.post<ApiResponse<SearchTestResponse>>(
    `/system-settings/search/${encodeURIComponent(code)}/test`,
    { query, service_type: serviceType, image_base64: imageBase64 },
    { timeout: 135_000 },
  )
  return response.data.data
}
