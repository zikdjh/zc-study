import apiClient, { type ApiResponse } from './client'

export type PluginSkill = {
  id: string
  name: string
  description?: string
  inputSchema?: Record<string, unknown>
  outputSchema?: Record<string, unknown>
  tools: string[]
  confirmation: 'never' | 'beforeWrite' | 'always'
  enabled?: boolean
}

export type LocalPlugin = {
  id: string
  name: string
  version: string
  apiVersion: string
  entrypoint: string
  status: 'ENABLED' | 'DISABLED' | string
  skills: PluginSkill[]
  tools: string[]
  permissions: Record<string, boolean | string[]>
  configSchema?: string | null
  errorMessage?: string | null
}

export async function listPlugins(): Promise<LocalPlugin[]> {
  const response = await apiClient.get<ApiResponse<LocalPlugin[]>>('/plugins')
  return response.data.data
}

export async function listPluginSkills(pluginId: string): Promise<PluginSkill[]> {
  const response = await apiClient.get<ApiResponse<PluginSkill[]>>(`/plugins/${encodeURIComponent(pluginId)}/skills`)
  return response.data.data
}
