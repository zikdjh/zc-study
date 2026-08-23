import apiClient, { type ApiResponse } from './client'
import type { LearningProfileSession, ProfileDimension } from '../features/learning/profileSession'

export type LearningCategory = {
  id: string
  name: string
  description?: string | null
  builtIn?: boolean
  sortOrder?: number
}

export type LearningProfile = {
  id: string
  name: string
  summary: string
  categoryId: string | null
  status: string
  version: number
  dimensions: Record<string, string[]>
  stats: Record<string, unknown>
  lastConversationAt?: string | null
  createdAt: string
  updatedAt: string
}

type ConversationMessage = {
  id: string
  sequence: number
  role: 'USER' | 'ASSISTANT'
  content: string
  createdAt: string
}

type ConversationPayload = {
  profile: LearningProfile
  conversation: { id: string; messageCount: number }
  messages: ConversationMessage[]
  reply?: string
}

const emptyDimensions: Record<ProfileDimension, string[]> = {
  goal: [],
  foundation: [],
  preference: [],
  rhythm: [],
  challenge: [],
}

export function toLearningSession(payload: ConversationPayload, profileName: string): LearningProfileSession {
  const messages = payload.messages.map((message) => ({
    id: message.id,
    role: message.role === 'USER' ? 'user' as const : 'assistant' as const,
    content: message.content,
  }))
  return {
    messages: messages.length > 0 ? messages : [{ id: 'profile-welcome', role: 'assistant', content: `这里是“${profileName}”的独立学习对话。我们可以像平常聊天一样聊聊最近在学什么、遇到了什么问题，画像会随着对话持续更新。` }],
    profile: { ...emptyDimensions, ...payload.profile.dimensions } as LearningProfileSession['profile'],
    draft: '',
  }
}

export async function listLearningCategories(): Promise<LearningCategory[]> {
  const response = await apiClient.get<ApiResponse<LearningCategory[]>>('/profile-categories')
  return response.data.data
}

export async function createLearningCategory(name: string): Promise<LearningCategory> {
  const response = await apiClient.post<ApiResponse<LearningCategory>>('/profile-categories', { name })
  return response.data.data
}

export async function renameLearningCategory(categoryId: string, name: string): Promise<LearningCategory> {
  const response = await apiClient.patch<ApiResponse<LearningCategory>>(`/profile-categories/${encodeURIComponent(categoryId)}`, { name })
  return response.data.data
}

export async function deleteLearningCategory(categoryId: string): Promise<void> {
  await apiClient.delete<ApiResponse<boolean>>(`/profile-categories/${encodeURIComponent(categoryId)}`)
}

export async function listLearningProfiles(): Promise<LearningProfile[]> {
  const response = await apiClient.get<ApiResponse<LearningProfile[]>>('/profiles')
  return response.data.data
}

export async function createLearningProfile(payload: { name: string; summary?: string; categoryId?: string | null }): Promise<LearningProfile> {
  const response = await apiClient.post<ApiResponse<LearningProfile>>('/profiles', payload)
  return response.data.data
}

export async function updateLearningProfile(profileId: string, payload: { name?: string; summary?: string; categoryId?: string | null }): Promise<LearningProfile> {
  const response = await apiClient.patch<ApiResponse<LearningProfile>>(`/profiles/${encodeURIComponent(profileId)}`, payload)
  return response.data.data
}

export async function getLearningConversation(profileId: string): Promise<ConversationPayload> {
  const response = await apiClient.get<ApiResponse<ConversationPayload>>(`/profiles/${encodeURIComponent(profileId)}/conversation`)
  return response.data.data
}

export async function sendLearningMessage(profileId: string, content: string): Promise<ConversationPayload> {
  const response = await apiClient.post<ApiResponse<ConversationPayload>>(`/profiles/${encodeURIComponent(profileId)}/messages`, { content })
  return response.data.data
}
