import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export type ThemeMode = 'dark' | 'light' | 'system'
export type PresetAccent = 'blue' | 'violet' | 'green' | 'cyan' | 'pink' | 'amber' | 'indigo' | 'emerald' | 'slate'
export type ThemeAccent = PresetAccent | 'custom'

export interface AccentOption {
  id: PresetAccent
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
  { id: 'slate', label: 'Slate', swatch: '#4c719e' },
]

const MODE_KEY = 'movienight_theme_mode'
const ACCENT_KEY = 'movienight_theme_accent'
const CUSTOM_ACCENT_KEY = 'movienight_theme_custom_accent'
const DEFAULT_CUSTOM_ACCENT = '#3b82f6'

const VALID_ACCENTS = new Set<string>([...ACCENT_OPTIONS.map((o) => o.id), 'custom'])

export function normalizeHexColor(value: string): string | null {
  const trimmed = value.trim()
  const hex = trimmed.startsWith('#') ? trimmed.slice(1) : trimmed
  if (/^[0-9a-fA-F]{3}$/.test(hex)) {
    const expanded = hex
      .split('')
      .map((ch) => ch + ch)
      .join('')
    return `#${expanded.toLowerCase()}`
  }
  if (/^[0-9a-fA-F]{6}$/.test(hex)) {
    return `#${hex.toLowerCase()}`
  }
  return null
}

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.slice(1)
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ]
}

function rgbToTriplet(r: number, g: number, b: number): string {
  return `${Math.round(r)} ${Math.round(g)} ${Math.round(b)}`
}

function rgbToHsl(r: number, g: number, b: number): [number, number, number] {
  const rn = r / 255
  const gn = g / 255
  const bn = b / 255
  const max = Math.max(rn, gn, bn)
  const min = Math.min(rn, gn, bn)
  const l = (max + min) / 2
  if (max === min) return [0, 0, l]
  const d = max - min
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min)
  let h = 0
  if (max === rn) {
    h = (gn - bn) / d + (gn < bn ? 6 : 0)
  } else if (max === gn) {
    h = (bn - rn) / d + 2
  } else {
    h = (rn - gn) / d + 4
  }
  h /= 6
  return [h, s, l]
}

function hslToRgb(h: number, s: number, l: number): [number, number, number] {
  if (s === 0) {
    const v = l * 255
    return [v, v, v]
  }
  const hue2rgb = (p: number, q: number, t: number) => {
    let tn = t
    if (tn < 0) tn += 1
    if (tn > 1) tn -= 1
    if (tn < 1 / 6) return p + (q - p) * 6 * tn
    if (tn < 1 / 2) return q
    if (tn < 2 / 3) return p + (q - p) * (2 / 3 - tn) * 6
    return p
  }
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s
  const p = 2 * l - q
  return [
    hue2rgb(p, q, h + 1 / 3) * 255,
    hue2rgb(p, q, h) * 255,
    hue2rgb(p, q, h - 1 / 3) * 255,
  ]
}

function buildBrandShades(hex: string): { c500: string; c600: string; c700: string } {
  const [r, g, b] = hexToRgb(hex)
  const [h, s, l] = rgbToHsl(r, g, b)
  const l600 = Math.max(0.05, l - 0.08)
  const l700 = Math.max(0.04, l - 0.16)
  const [r6, g6, b6] = hslToRgb(h, s, l600)
  const [r7, g7, b7] = hslToRgb(h, s, l700)
  return {
    c500: rgbToTriplet(r, g, b),
    c600: rgbToTriplet(r6, g6, b6),
    c700: rgbToTriplet(r7, g7, b7),
  }
}

export const useThemeStore = defineStore('theme', () => {
  const storedAccent = localStorage.getItem(ACCENT_KEY) || 'blue'
  const mode = ref<ThemeMode>((localStorage.getItem(MODE_KEY) as ThemeMode) || 'dark')
  const accent = ref<ThemeAccent>(VALID_ACCENTS.has(storedAccent) ? (storedAccent as ThemeAccent) : 'blue')
  const customAccent = ref<string>(
    normalizeHexColor(localStorage.getItem(CUSTOM_ACCENT_KEY) || '') || DEFAULT_CUSTOM_ACCENT,
  )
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

    if (accent.value === 'custom') {
      const shades = buildBrandShades(customAccent.value)
      root.style.setProperty('--brand-500', shades.c500)
      root.style.setProperty('--brand-600', shades.c600)
      root.style.setProperty('--brand-700', shades.c700)
    } else {
      root.style.removeProperty('--brand-500')
      root.style.removeProperty('--brand-600')
      root.style.removeProperty('--brand-700')
    }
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

  function setCustomAccent(hex: string): boolean {
    const normalized = normalizeHexColor(hex)
    if (!normalized) return false
    customAccent.value = normalized
    localStorage.setItem(CUSTOM_ACCENT_KEY, normalized)
    accent.value = 'custom'
    localStorage.setItem(ACCENT_KEY, 'custom')
    applyTheme()
    return true
  }

  return {
    mode,
    accent,
    customAccent,
    effectiveMode,
    init,
    setMode,
    setAccent,
    setCustomAccent,
  }
})
