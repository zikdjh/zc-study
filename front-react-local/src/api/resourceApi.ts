import apiClient from './client'

export type ResourceType = 'DOCUMENT' | 'IMAGE' | 'VIDEO' | 'ARTICLE' | 'POST'
export type ResourceStatus = 'ACTIVE' | 'ARCHIVED'
export type ResourceOrigin = 'GENERATED' | 'IMPORTED' | 'SEARCH'
export type StorageMode = 'REMOTE_REFERENCE' | 'LOCAL_FILE'

export type ResourceRecord = {
  id: string
  resourceType: ResourceType
  origin: ResourceOrigin | string
  storageMode: StorageMode
  status: ResourceStatus
  title: string
  summary: string | null
  content: string | null
  relativePath: string | null
  sourceUrl: string | null
  canonicalUrl: string | null
  sourceSite: string | null
  author: string | null
  publishedAt: string | null
  previewUrl: string | null
  thumbnailPath: string | null
  folder: string | null
  tags: string[]
  mimeType: string | null
  sizeBytes: number | null
  sha256: string | null
  isFavorite: boolean
  metadata: Record<string, unknown>
  updatedAt: string
  createdAt: string
}

export type ResourceFilters = {
  query?: string
  resourceType?: string
  status?: string
  folder?: string
  storageMode?: string
}

export async function listResources(filters: ResourceFilters = {}): Promise<ResourceRecord[]> {
  const response = await apiClient.get<{ data: ResourceRecord[] }>('/resources', { params: filters })
  return response.data.data
}

export async function createRemoteResource(input: {
  title: string
  resourceType: ResourceType
  sourceUrl: string
  summary?: string
  sourceSite?: string
  author?: string
  publishedAt?: string
  previewUrl?: string
  folder?: string
  tags?: string[]
  metadata?: Record<string, unknown>
}): Promise<ResourceRecord> {
  const response = await apiClient.post<{ data: ResourceRecord }>('/resources', {
    ...input,
    storageMode: 'REMOTE_REFERENCE',
    origin: 'SEARCH',
  })
  return response.data.data
}

export async function importLocalResource(file: File): Promise<ResourceRecord> {
  const form = new FormData()
  form.append('file', file)
  const response = await apiClient.postForm<{ data: ResourceRecord }>('/resources/import', form, {
    timeout: 0,
  })
  return response.data.data
}

export async function updateResource(id: string, input: { title?: string; status?: ResourceStatus; folder?: string; tags?: string[]; isFavorite?: boolean; summary?: string }): Promise<ResourceRecord> {
  const response = await apiClient.patch<{ data: ResourceRecord }>(`/resources/${id}`, input)
  return response.data.data
}

export async function deleteResource(id: string): Promise<void> {
  await apiClient.delete(`/resources/${id}`)
}

export async function openRemoteResource(id: string): Promise<{ url: string }> {
  const response = await apiClient.get<{ data: { url: string } }>(`/resources/${id}/open`)
  return response.data.data
}

export async function saveRemoteResourceLocally(id: string): Promise<ResourceRecord> {
  const response = await apiClient.post<{ data: ResourceRecord }>(`/resources/${id}/local-copy`)
  return response.data.data
}

export async function removeResourceLocalCopy(id: string): Promise<ResourceRecord> {
  const response = await apiClient.delete<{ data: ResourceRecord }>(`/resources/${id}/local-copy`)
  return response.data.data
}

export function localResourceContentUrl(id: string, download = false): string {
  const baseUrl = String(apiClient.defaults.baseURL || '/api').replace(/\/$/, '')
  return `${baseUrl}/resources/${encodeURIComponent(id)}/content${download ? '?download=true' : ''}`
}
