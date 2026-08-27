import axios from 'axios'
import apiClient, { type ApiResponse } from './client'

export type ChatConversation = {
  id: string
  title: string
  summary?: string | null
  status: string
  modelConfigurationId?: string | null
  messageCount: number
  lastMessageAt?: string | null
  createdAt: string
  updatedAt: string
}

type ChatContentPartBase = {
  title?: string | null
  attachmentId?: string | null
  resourceId?: string | null
  url?: string | null
  thumbnailUrl?: string | null
  mimeType?: string | null
  sizeBytes?: number | null
  width?: number | null
  height?: number | null
  durationSeconds?: number | null
  alt?: string | null
  resultKind?: 'article' | 'image' | 'video' | null
  sourceName?: string | null
  sourceUrl?: string | null
  snippet?: string | null
  publishedAt?: string | null
  metadata?: Record<string, unknown>
}

export type ChatContentPart = ChatContentPartBase & (
  | { type: 'text'; content: string }
  | { type: 'document'; content: string; format?: string | null }
  | { type: 'code'; content: string; language?: string | null }
  | { type: 'image'; content?: string | null }
  | { type: 'video'; content?: string | null }
  | { type: 'file'; content?: string | null }
  | { type: 'search_result'; content?: string | null }
)

export type ChatMessage = {
  id: string
  conversationId: string
  sequence: number
  role: 'USER' | 'ASSISTANT' | 'SYSTEM'
  content: string
  parts: ChatContentPart[]
  status: string
  tokenCount?: number | null
  metadata: Record<string, unknown>
  createdAt: string
}

export type ChatRun = {
  id: string
  conversationId: string
  modelConfigurationId?: string | null
  status: string
  webSearchEnabled: boolean
  errorMessage?: string | null
}

export type StartChatRunResult = {
  run: ChatRun
  userMessage: ChatMessage
  model: {
    id: string
    name: string
    contextWindow: number
    compressionContextWindow: number
  }
  confirmationRequired: boolean
  skillRuns: Array<{
    id: string
    pluginId: string
    skillId: string
    status: string
    requestedPermissions: string[]
  }>
}

export async function listChatConversations(): Promise<ChatConversation[]> {
  const response = await apiClient.get<ApiResponse<ChatConversation[]>>('/chat/conversations')
  return response.data.data
}

export async function createChatConversation(payload: {
  title?: string
  modelConfigurationId?: string
} = {}): Promise<ChatConversation> {
  const response = await apiClient.post<ApiResponse<ChatConversation>>('/chat/conversations', {
    title: payload.title || '新会话',
    modelConfigurationId: payload.modelConfigurationId,
  })
  return response.data.data
}

export async function updateChatConversation(
  conversationId: string,
  payload: { title?: string; modelConfigurationId?: string },
): Promise<ChatConversation> {
  const response = await apiClient.patch<ApiResponse<ChatConversation>>(
    `/chat/conversations/${encodeURIComponent(conversationId)}`,
    payload,
  )
  return response.data.data
}

export async function deleteChatConversation(conversationId: string): Promise<void> {
  await apiClient.delete<ApiResponse<boolean>>(`/chat/conversations/${encodeURIComponent(conversationId)}`)
}

export async function listChatMessages(conversationId: string): Promise<ChatMessage[]> {
  const response = await apiClient.get<ApiResponse<ChatMessage[]>>(
    `/chat/conversations/${encodeURIComponent(conversationId)}/messages`,
  )
  return response.data.data
}

export async function startChatRun(
  conversationId: string,
  payload: {
    content: string
    parts: ChatContentPart[]
    modelConfigurationId: string
    webSearchEnabled: boolean
    skillIds?: string[]
    skillConfirmationAccepted?: boolean
  },
): Promise<StartChatRunResult> {
  const response = await apiClient.post<ApiResponse<StartChatRunResult>>(
    `/chat/conversations/${encodeURIComponent(conversationId)}/runs`,
    payload,
  )
  return response.data.data
}

export async function cancelChatRun(runId: string): Promise<void> {
  await apiClient.post<ApiResponse<boolean>>(`/chat/runs/${encodeURIComponent(runId)}/cancel`)
}

export async function confirmChatRun(runId: string, accepted: boolean): Promise<ChatRun> {
  const response = await apiClient.post<ApiResponse<ChatRun>>(
    `/chat/runs/${encodeURIComponent(runId)}/confirm`,
    { accepted },
  )
  return response.data.data
}

type RunEventHandlers = {
  onDelta: (payload: { delta: string }) => void
  onContext?: (payload: {
    estimatedTokens: number
    contextWindow: number
    compressionContextWindow: number
  }) => void
  onCompleted: (payload: { message: ChatMessage }) => void
  onConfirmationRequired?: (payload: { runId: string; message: string }) => void
  onConfirmationAccepted?: (payload: { runId: string; message: string }) => void
  onConfirmationRejected?: (payload: { runId: string; message: string }) => void
  onToolStarted?: (payload: {
    toolCallId: string
    toolName: string
  }) => void
  onToolCompleted?: (payload: {
    toolCallId: string
    status: string
    metadata?: {
      query?: string
      provider?: string
      providers?: string[]
      successfulProviders?: string[]
      total?: number
      intersectionTotal?: number
      averageMatchScore?: number
      subAgentCount?: number
      successfulSubAgents?: number
      apiCallCount?: number
      workers?: Array<{
        name: string
        status: string
        providers?: string[]
        intersectionTotal?: number
        averageMatchScore?: number
        total?: number
        error?: string
      }>
      durationMs?: number
    }
  }) => void
  onFailed: (payload: { message: string }) => void
  onCancelled: () => void
}

export function subscribeChatRun(runId: string, handlers: RunEventHandlers): EventSource {
  const baseUrl = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')
  const source = new EventSource(`${baseUrl}/chat/runs/${encodeURIComponent(runId)}/events`)

  source.addEventListener('context.updated', (event) => {
    handlers.onContext?.(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('confirmation.required', (event) => {
    handlers.onConfirmationRequired?.(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('confirmation.accepted', (event) => {
    handlers.onConfirmationAccepted?.(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('confirmation.rejected', (event) => {
    handlers.onConfirmationRejected?.(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('message.delta', (event) => {
    handlers.onDelta(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('tool.started', (event) => {
    handlers.onToolStarted?.(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('tool.completed', (event) => {
    handlers.onToolCompleted?.(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('message.completed', (event) => {
    handlers.onCompleted(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('run.failed', (event) => {
    handlers.onFailed(JSON.parse((event as MessageEvent<string>).data))
  })
  source.addEventListener('run.cancelled', () => handlers.onCancelled())
  return source
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string' && detail) return detail
  }
  return error instanceof Error && error.message ? error.message : fallback
}
