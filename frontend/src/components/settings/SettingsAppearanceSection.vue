<template>
  <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5">
    <div>
      <h2 class="text-lg font-bold text-white">Appearance</h2>
      <p class="text-xs text-slate-400 mt-0.5">Choose light, dark, or match your device, plus an accent color theme.</p>
    </div>

    <div>
      <div class="text-xs font-medium text-slate-300 mb-2">Theme Mode</div>
      <div class="grid grid-cols-3 gap-2 max-w-sm">
        <button
          v-for="opt in modeOptions"
          :key="opt.id"
          type="button"
          class="inline-flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition-colors"
          :class="themeStore.mode === opt.id
            ? 'bg-brand-500 border-brand-500 text-white shadow-sm'
            : 'bg-navy-900 border-navy-700 text-slate-300 hover:bg-navy-800'"
          @click="themeStore.setMode(opt.id)"
        >
          <component :is="opt.icon" class="h-4 w-4" />
          <span>{{ opt.label }}</span>
        </button>
      </div>
    </div>

    <div>
      <div class="text-xs font-medium text-slate-300 mb-2">Accent Color</div>
      <div class="flex flex-wrap items-center gap-2.5">
        <button
          v-for="opt in ACCENT_OPTIONS"
          :key="opt.id"
          type="button"
          class="h-8 w-8 rounded-full border-2 transition-transform hover:scale-110"
          :class="themeStore.accent === opt.id ? 'border-slate-100 ring-2 ring-brand-500/40 scale-110' : 'border-transparent'"
          :style="{ backgroundColor: opt.swatch }"
          :title="opt.label"
          :aria-label="`${opt.label} accent theme`"
          @click="themeStore.setAccent(opt.id)"
        />
        <button
          type="button"
          class="h-8 w-8 rounded-full border-2 flex items-center justify-center transition-transform hover:scale-110"
          :class="themeStore.accent === 'custom' ? 'border-slate-100 ring-2 ring-brand-500/40 scale-110' : 'border-navy-600 border-dashed'"
          :style="{ backgroundColor: themeStore.customAccent }"
          title="Custom"
          aria-label="Custom accent theme"
          @click="themeStore.setAccent('custom')"
        >
          <Pipette class="h-3.5 w-3.5 text-white drop-shadow" />
        </button>
      </div>

      <div class="mt-3 flex flex-wrap items-center gap-2.5">
        <label for="custom-accent-picker" class="text-xs text-slate-400">
          Custom
        </label>
        <input
          id="custom-accent-picker"
          type="color"
          :value="themeStore.customAccent"
          aria-label="Pick a custom accent color"
          class="h-9 w-11 cursor-pointer rounded-lg border border-navy-700 bg-navy-900 p-1"
          @input="onCustomAccentPick"
        />
        <input
          id="custom-accent-hex"
          v-model="customHexInput"
          type="text"
          maxlength="7"
          placeholder="#3b82f6"
          aria-label="Custom accent hex color code"
          spellcheck="false"
          class="w-28 rounded-xl bg-navy-900 border px-3 py-1.5 font-mono text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          :class="customHexInvalid ? 'border-rose-500' : 'border-navy-700'"
          @input="onCustomHexInput"
          @blur="onCustomHexBlur"
        />
        <span v-if="customHexInvalid" class="text-[11px] text-rose-400">
          Use a hex code like #3b82f6
        </span>
      </div>
    </div>

    <div>
      <label for="movies-per-page" class="block text-xs font-medium text-slate-300 mb-2">
        Movies per page
      </label>
      <select
        id="movies-per-page"
        :value="moviesStore.pageSize"
        class="w-full max-w-xs rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        @change="onPageSizeChange"
      >
        <option v-for="size in PAGE_SIZE_OPTIONS" :key="size" :value="size">
          {{ size }} movies per page
        </option>
      </select>
      <p class="text-[11px] text-slate-400 mt-1.5">
        Applies immediately to your shared movie list on this device.
      </p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Monitor, Moon, Pipette, Sun } from 'lucide-vue-next'
import { PAGE_SIZE_OPTIONS, useMoviesStore } from '@/stores/movies'
import { ACCENT_OPTIONS, normalizeHexColor, useThemeStore, type ThemeMode } from '@/stores/theme'
import { useToastStore } from '@/stores/toast'

const moviesStore = useMoviesStore()
const themeStore = useThemeStore()
const toast = useToastStore()

const customHexInput = ref(themeStore.customAccent)
const customHexInvalid = ref(false)

const modeOptions: { id: ThemeMode; label: string; icon: typeof Moon }[] = [
  { id: 'dark', label: 'Dark', icon: Moon },
  { id: 'light', label: 'Light', icon: Sun },
  { id: 'system', label: 'System', icon: Monitor },
]

function onCustomAccentPick(event: Event) {
  const target = event.target as HTMLInputElement
  customHexInput.value = target.value
  customHexInvalid.value = false
  themeStore.setCustomAccent(target.value)
}

function onCustomHexInput() {
  const raw = customHexInput.value.trim()
  if (!raw) {
    customHexInvalid.value = false
    return
  }
  const normalized = normalizeHexColor(raw)
  if (normalized) {
    customHexInvalid.value = false
    themeStore.setCustomAccent(normalized)
  } else {
    customHexInvalid.value = true
  }
}

function onCustomHexBlur() {
  const normalized = normalizeHexColor(customHexInput.value)
  if (normalized) {
    customHexInput.value = normalized
    customHexInvalid.value = false
    themeStore.setCustomAccent(normalized)
  } else {
    customHexInput.value = themeStore.customAccent
    customHexInvalid.value = false
  }
}

async function onPageSizeChange(event: Event) {
  const target = event.target as HTMLSelectElement
  const next = Number(target.value)
  if (!Number.isFinite(next)) return
  try {
    await moviesStore.setPageSize(next)
    toast.success(`Showing ${next} movies per page`)
  } catch {
    toast.error('Could not update movies per page')
  }
}
</script>
