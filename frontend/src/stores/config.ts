import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'

interface PublicConfig {
  sidebar_heading: string
  movie_list_heading: string
  sidebar_logo_url: string
  email_enabled: boolean
}

export const useConfigStore = defineStore('config', () => {
  const sidebarHeading = ref('Movie Night')
  const movieListHeading = ref('Shared Movie List')
  const sidebarLogoUrl = ref('')
  const emailEnabled = ref(false)
  const loaded = ref(false)

  function applyConfig(data: Partial<PublicConfig>) {
    if (data.sidebar_heading !== undefined) {
      sidebarHeading.value = data.sidebar_heading.trim() || 'Movie Night'
    }
    if (data.movie_list_heading !== undefined) {
      movieListHeading.value = data.movie_list_heading.trim() || 'Shared Movie List'
    }
    if (data.sidebar_logo_url !== undefined) {
      sidebarLogoUrl.value = data.sidebar_logo_url.trim()
    }
    if (data.email_enabled !== undefined) {
      emailEnabled.value = Boolean(data.email_enabled)
    }
  }

  async function fetchConfig(force = false) {
    if (loaded.value && !force) return
    try {
      const { data } = await api.get<PublicConfig>('/config')
      applyConfig(data)
      loaded.value = true
    } catch {
      // Keep default headings if backend config endpoint is unavailable
    }
  }

  return {
    sidebarHeading,
    movieListHeading,
    sidebarLogoUrl,
    emailEnabled,
    loaded,
    applyConfig,
    fetchConfig,
  }
})
