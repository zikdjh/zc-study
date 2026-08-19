import apiClient, { type ApiResponse } from './client'
import type { ThemePreset } from '../themes/themeTypes'

type ThemeConfigurationPayload = {
  id: string
  label: string
  description: string
  tokens: ThemePreset['tokens']
  background: NonNullable<ThemePreset['background']>
}

function toTheme(payload: ThemeConfigurationPayload): ThemePreset {
  return {
    id: payload.id as ThemePreset['id'],
    label: payload.label,
    description: payload.description,
    tokens: payload.tokens,
    background: payload.background,
    custom: true,
  }
}

export async function listCustomThemes(): Promise<ThemePreset[]> {
  const response = await apiClient.get<ApiResponse<ThemeConfigurationPayload[]>>('/themes')
  return response.data.data.map(toTheme)
}

export async function saveThemeConfiguration(theme: ThemePreset): Promise<ThemePreset> {
  const response = await apiClient.put<ApiResponse<ThemeConfigurationPayload>>(`/themes/${encodeURIComponent(theme.id)}`, {
    label: theme.label,
    description: theme.description,
    tokens: theme.tokens,
    background: theme.background ? { ...theme.background, image: null } : {},
  })
  return toTheme(response.data.data)
}

export async function deleteThemeConfiguration(themeId: ThemePreset['id']): Promise<void> {
  await apiClient.delete<ApiResponse<boolean>>(`/themes/${encodeURIComponent(themeId)}`)
}
