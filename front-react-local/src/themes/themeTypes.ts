export type BuiltInThemeId =
  | 'research-light'
  | 'graphite-night'
  | 'warm-paper'
  | 'ocean-lab'

export type ThemeId = BuiltInThemeId | `custom-${string}`

export type ThemeTokens = {
  brand: string
  brandStrong: string
  canvas: string
  surface: string
  surfaceMuted: string
  text: string
  textMuted: string
  border: string
  borderOpacity?: string
  sidebar: string
  sidebarText: string
  success: string
  warning: string
  danger: string
  shadow: string
}

export type ThemeBackground = {
  image: string | null
  imageKey?: string | null
  opacity: number
  blur: number
  position: string
  size: 'cover' | 'contain'
  overlayOpacity: number
}

export type ThemePreset = {
  id: ThemeId
  label: string
  description: string
  tokens: ThemeTokens
  background?: ThemeBackground
  custom?: boolean
}
