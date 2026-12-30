import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export type ThemeMode = 'dark' | 'light' | 'system'
export type ThemeAccent = 'blue' | 'violet' | 'green' | 'cyan' | 'pink' | 'amber' | 'indigo' | 'emerald'

export interface AccentOption {
  id: ThemeAccent
  label: string
  swatch: string
}

export const ACCENT_OPTIONS: AccentOption[] = [
  { id: 'violet', label: 'Violet', swatch: '#7c3aed' },
  { id: 'green', label: 'Green', swatch: '#22c55e' },
  { id: 'blue', label: 'Blue', swatch: '#3b82f6' },
  { id: 'cyan', label: 'Cyan', swatch: '#06b6d4' },
  { id: 'pink', label: 'Pink', swatch: '#ec4899' },
  { id: 'amber', label: 'Amber', swatch: '#f59e0b' },
  { id: 'indigo', label: 'Indigo', swatch: '#6366f1' },
  { id: 'emerald', label: 'Emerald', swatch: '#10b981' },
]

const MODE_KEY = 'movienight_theme_mode'
const ACCENT_KEY = 'movienight_theme_accent'

export const useThemeStore = defineStore('theme', () => {
  const mode = ref<ThemeMode>((localStorage.getItem(MODE_KEY) as ThemeMode) || 'dark')
  const accent = ref<ThemeAccent>((localStorage.getItem(ACCENT_KEY) as ThemeAccent) || 'blue')
  const systemPrefersDark = ref(true)

  const effectiveMode = computed<'dark' | 'light'>(() => {
    if (mode.value === 'system') {
      return systemPrefersDark.value ? 'dark' : 'light'
    }
    return mode.value
  })

  let mediaQuery: MediaQueryList | null = null

  function applyTheme() {
    const root = document.documentElement
    const resolved = effectiveMode.value
    root.classList.toggle('dark', resolved === 'dark')
    root.classList.toggle('light', resolved === 'light')
    root.setAttribute('data-accent', accent.value)
  }

  function handleSystemChange(e: MediaQueryListEvent) {
    systemPrefersDark.value = e.matches
    if (mode.value === 'system') {
      applyTheme()
    }
  }

  function init() {
    if (typeof window !== 'undefined' && window.matchMedia) {
      mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
      systemPrefersDark.value = mediaQuery.matches
      mediaQuery.addEventListener('change', handleSystemChange)
    }
    applyTheme()
  }

  function setMode(next: ThemeMode) {
    mode.value = next
    localStorage.setItem(MODE_KEY, next)
    applyTheme()
  }

  function setAccent(next: ThemeAccent) {
    accent.value = next
    localStorage.setItem(ACCENT_KEY, next)
    applyTheme()
  }

  return {
    mode,
    accent,
    effectiveMode,
    init,
    setMode,
    setAccent,
  }
})
