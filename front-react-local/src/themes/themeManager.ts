import { defaultThemeId, themePresets } from './themePresets'
import type { ThemeId, ThemePreset } from './themeTypes'

const themeStorageKey = 'agent.local.theme'

export function getStoredTheme(): ThemeId {
  try {
    const value = window.localStorage.getItem(themeStorageKey) as ThemeId | null
    return value && value in themePresets ? value : defaultThemeId
  } catch {
    return defaultThemeId
  }
}

export function applyTheme(theme: ThemePreset): void {
  const root = document.documentElement
  root.dataset.theme = theme.id

  Object.entries(theme.tokens).forEach(([name, value]) => {
    root.style.setProperty(`--app-${name.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`, value)
  })
}

export function saveTheme(themeId: ThemeId): void {
  try {
    window.localStorage.setItem(themeStorageKey, themeId)
  } catch {
    // Private browsing or restricted storage should not block the UI.
  }
}
