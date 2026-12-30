import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'

interface PublicConfig {
  sidebar_heading: string
  movie_list_heading: string
  sidebar_logo_url: string
}

export const useConfigStore = defineStore('config', () => {
  const sidebarHeading = ref('Movie Night')
  const movieListHeading = ref('Shared Movie List')
  const sidebarLogoUrl = ref('')
  const loaded = ref(false)

  async function fetchConfig() {
    if (loaded.value) return
    try {
      const { data } = await api.get<PublicConfig>('/config')
      if (data.sidebar_heading) sidebarHeading.value = data.sidebar_heading
      if (data.movie_list_heading) movieListHeading.value = data.movie_list_heading
      if (data.sidebar_logo_url) sidebarLogoUrl.value = data.sidebar_logo_url.trim()
      loaded.value = true
    } catch {
      // Keep default headings if backend config endpoint is unavailable
    }
  }

  return {
    sidebarHeading,
    movieListHeading,
    sidebarLogoUrl,
    loaded,
    fetchConfig,
  }
})
