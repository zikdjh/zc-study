import { defaultThemeId, themePresets } from './themePresets'
import type { ThemeBackground, ThemeId, ThemePreset } from './themeTypes'

const themeStorageKey = 'agent.local.theme'
const customThemesStorageKey = 'agent.local.custom-themes'

const defaultBackground: ThemeBackground = {
  image: null,
  opacity: 0,
  blur: 0,
  position: 'center',
}

function isTheme(value: unknown): value is ThemePreset {
  if (!value || typeof value !== 'object') return false
  const candidate = value as Partial<ThemePreset>
  return typeof candidate.id === 'string'
    && typeof candidate.label === 'string'
    && typeof candidate.description === 'string'
    && !!candidate.tokens
}

function getColorScheme(color: string): 'light' | 'dark' {
  const normalized = color.replace('#', '')
  if (!/^[0-9a-f]{6}$/i.test(normalized)) return 'light'
  const [red, green, blue] = [0, 2, 4].map((index) => Number.parseInt(normalized.slice(index, index + 2), 16) / 255)
  const luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
  return luminance < 0.5 ? 'dark' : 'light'
}

export function getAvailableThemes(): ThemePreset[] {
  let customThemes: ThemePreset[] = []
  try {
    const stored = window.localStorage.getItem(customThemesStorageKey)
    const parsed = stored ? JSON.parse(stored) : []
    customThemes = Array.isArray(parsed) ? parsed.filter(isTheme) : []
  } catch {
    customThemes = []
  }
  return [...Object.values(themePresets), ...customThemes]
}

export function getTheme(themeId: ThemeId): ThemePreset {
  return getAvailableThemes().find((theme) => theme.id === themeId) ?? themePresets[defaultThemeId]
}

export function getStoredTheme(): ThemeId {
  try {
    const value = window.localStorage.getItem(themeStorageKey) as ThemeId | null
    return value && getAvailableThemes().some((theme) => theme.id === value) ? value : defaultThemeId
  } catch {
    return defaultThemeId
  }
}

export function applyTheme(theme: ThemePreset): void {
  const root = document.documentElement
  root.dataset.theme = theme.id
  root.style.colorScheme = getColorScheme(theme.tokens.canvas)

  Object.entries(theme.tokens).forEach(([name, value]) => {
    root.style.setProperty(`--app-${name.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`, value)
  })

  root.style.setProperty('--td-brand-color', theme.tokens.brand)
  root.style.setProperty('--td-brand-color-hover', theme.tokens.brandStrong)
  root.style.setProperty('--td-brand-color-active', theme.tokens.brandStrong)
  root.style.setProperty('--td-brand-color-focus', `color-mix(in srgb, ${theme.tokens.brand} 18%, transparent)`)
  root.style.setProperty('--td-bg-color-page', theme.tokens.canvas)
  root.style.setProperty('--td-bg-color-container', theme.tokens.surface)
  root.style.setProperty('--td-bg-color-container-hover', theme.tokens.surfaceMuted)
  root.style.setProperty('--td-bg-color-container-active', theme.tokens.surfaceMuted)
  root.style.setProperty('--td-text-color-primary', theme.tokens.text)
  root.style.setProperty('--td-text-color-secondary', theme.tokens.textMuted)
  root.style.setProperty('--td-text-color-placeholder', theme.tokens.textMuted)
  root.style.setProperty('--td-border-level-1-color', theme.tokens.border)
  root.style.setProperty('--td-border-level-2-color', theme.tokens.border)

  const background = { ...defaultBackground, ...theme.background }
  root.style.setProperty('--app-background-image', background.image ? `url("${background.image}")` : 'none')
  root.style.setProperty('--app-background-opacity', String(background.opacity))
  root.style.setProperty('--app-background-blur', `${background.blur}px`)
  root.style.setProperty('--app-background-position', background.position)
}

export function saveTheme(themeId: ThemeId): void {
  try {
    window.localStorage.setItem(themeStorageKey, themeId)
  } catch {
    // Private browsing or restricted storage should not block the UI.
  }
}

export function saveCustomTheme(theme: ThemePreset): void {
  try {
    const customThemes = getAvailableThemes().filter((item) => item.custom && item.id !== theme.id)
    const serializableTheme = {
      ...theme,
      custom: true,
      background: theme.background ? { ...theme.background, image: null } : undefined,
    }
    window.localStorage.setItem(customThemesStorageKey, JSON.stringify([...customThemes, serializableTheme]))
  } catch {
    // Private browsing or restricted storage should not block the editor.
  }
}

export function deleteCustomTheme(themeId: ThemeId): void {
  try {
    const customThemes = getAvailableThemes().filter((item) => item.custom && item.id !== themeId)
    window.localStorage.setItem(customThemesStorageKey, JSON.stringify(customThemes))
  } catch {
    // Private browsing or restricted storage should not block the editor.
  }
}
