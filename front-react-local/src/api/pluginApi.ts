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
  checksum?: string | null
  installPath?: string | null
  errorMessage?: string | null
}

export type SkillRun = {
  id: string
  chatRunId?: string | null
  pluginId: string
  skillId: string
  status: string
  requestedPermissions: string[]
  toolCalls: Array<Record<string, unknown>>
  errorMessage?: string | null
  startedAt?: string | null
  finishedAt?: string | null
  createdAt?: string | null
}

export async function listPlugins(): Promise<LocalPlugin[]> {
  const response = await apiClient.get<ApiResponse<LocalPlugin[]>>('/plugins')
  return response.data.data
}

export async function listPluginSkills(pluginId: string): Promise<PluginSkill[]> {
  const response = await apiClient.get<ApiResponse<PluginSkill[]>>(`/plugins/${encodeURIComponent(pluginId)}/skills`)
  return response.data.data
}

export async function getPluginConfigSchema(pluginId: string): Promise<Record<string, unknown>> {
  const response = await apiClient.get<ApiResponse<Record<string, unknown>>>(`/plugins/${encodeURIComponent(pluginId)}/config-schema`)
  return response.data.data
}

export async function setPluginStatus(pluginId: string, enabled: boolean): Promise<LocalPlugin> {
  const response = await apiClient.patch<ApiResponse<LocalPlugin>>(`/plugins/${encodeURIComponent(pluginId)}`, { enabled })
  return response.data.data
}

export async function deletePlugin(pluginId: string): Promise<void> {
  await apiClient.delete(`/plugins/${encodeURIComponent(pluginId)}`)
}

export async function uploadPluginPackage(file: File): Promise<LocalPlugin> {
  const form = new FormData()
  form.append('package', file)
  const response = await apiClient.post<ApiResponse<LocalPlugin>>('/plugins/install-package', form)
  return response.data.data
}

export async function listSkillRuns(limit = 50): Promise<SkillRun[]> {
  const response = await apiClient.get<ApiResponse<SkillRun[]>>('/skill-runs', { params: { limit } })
  return response.data.data
}
