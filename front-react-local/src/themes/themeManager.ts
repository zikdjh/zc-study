import { defaultThemeId, themePresets } from './themePresets'
import type { ThemeBackground, ThemeId, ThemePreset } from './themeTypes'

const themeStorageKey = 'agent.local.theme'
const legacyCustomThemesStorageKey = 'agent.local.custom-themes'

export const defaultThemeBackground: ThemeBackground = {
  image: null,
  opacity: 0.82,
  blur: 0,
  position: 'center',
  size: 'cover',
  overlayOpacity: 0.32,
}

function isThemeId(value: string): value is ThemeId {
  return value.length > 0
}

function getColorScheme(color: string): 'light' | 'dark' {
  const normalized = color.replace('#', '')
  if (!/^[0-9a-f]{6}$/i.test(normalized)) return 'light'
  const [red, green, blue] = [0, 2, 4].map((index) => Number.parseInt(normalized.slice(index, index + 2), 16) / 255)
  const luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
  return luminance < 0.5 ? 'dark' : 'light'
}

export function getAvailableThemes(): ThemePreset[] {
  try {
    window.localStorage.removeItem(legacyCustomThemesStorageKey)
  } catch {
    // Legacy cache cleanup should not block built-in themes.
  }
  return Object.values(themePresets)
}

export function getTheme(themeId: ThemeId): ThemePreset {
  return getAvailableThemes().find((theme) => theme.id === themeId) ?? themePresets[defaultThemeId]
}

export function getStoredTheme(): ThemeId {
  try {
    const value = window.localStorage.getItem(themeStorageKey) as ThemeId | null
    return value && isThemeId(value) ? value : defaultThemeId
  } catch {
    return defaultThemeId
  }
}

export function applyTheme(theme: ThemePreset): void {
  const root = document.documentElement
  root.dataset.theme = theme.id
  root.style.colorScheme = getColorScheme(theme.tokens.canvas)
  const borderOpacity = Math.min(1, Math.max(0, Number(theme.tokens.borderOpacity ?? '1')))
  const resolvedBorder = `color-mix(in srgb, ${theme.tokens.border} ${Math.round(borderOpacity * 100)}%, transparent)`

  Object.entries(theme.tokens).forEach(([name, value]) => {
    root.style.setProperty(`--app-${name.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`, value)
  })
  root.style.setProperty('--app-border-base', theme.tokens.border)
  root.style.setProperty('--app-border-opacity', String(borderOpacity))
  root.style.setProperty('--app-border', resolvedBorder)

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
  root.style.setProperty('--td-component-border', resolvedBorder)
  root.style.setProperty('--td-border-level-1-color', resolvedBorder)
  root.style.setProperty('--td-border-level-2-color', resolvedBorder)

  const background = { ...defaultThemeBackground, ...theme.background }
  root.dataset.themeBackground = background.image ? 'image' : 'none'
  root.style.setProperty('--app-background-image', background.image ? `url("${background.image}")` : 'none')
  root.style.setProperty('--app-background-opacity', String(background.opacity))
  root.style.setProperty('--app-background-blur', `${background.blur}px`)
  root.style.setProperty('--app-background-position', background.position)
  root.style.setProperty('--app-background-size', background.size)
  root.style.setProperty('--app-background-overlay-opacity', String(background.overlayOpacity))
}

export function saveTheme(themeId: ThemeId): void {
  try {
    window.localStorage.setItem(themeStorageKey, themeId)
  } catch {
    // Private browsing or restricted storage should not block the UI.
  }
}
