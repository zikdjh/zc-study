export type ThemeId =
  | 'research-light'
  | 'graphite-night'
  | 'warm-paper'
  | 'ocean-lab'

export type ThemeTokens = {
  brand: string
  brandStrong: string
  canvas: string
  surface: string
  surfaceMuted: string
  text: string
  textMuted: string
  border: string
  sidebar: string
  sidebarText: string
  success: string
  warning: string
  danger: string
  shadow: string
}

export type ThemePreset = {
  id: ThemeId
  label: string
  description: string
  tokens: ThemeTokens
}
