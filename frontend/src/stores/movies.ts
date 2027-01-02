import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type {
  MovieCounts,
  MovieCreatePayload,
  MovieDetail,
  MovieListResponse,
  MovieSummary,
  WatchToggleResponse,
} from '@/types'

export type MovieStatusFilter = 'all' | 'watched' | 'unwatched'

const PAGE_SIZE_KEY = 'movienight_page_size'
export const PAGE_SIZE_OPTIONS = [8, 12, 16, 24, 50, 100] as const
const DEFAULT_PAGE_SIZE = 16

function loadSavedPageSize(): number {
  try {
    const raw = window.localStorage.getItem(PAGE_SIZE_KEY)
    const parsed = raw ? Number(raw) : NaN
    if (Number.isInteger(parsed) && parsed >= 1 && parsed <= 100) {
      return parsed
    }
  } catch {
    // ignore storage errors
  }
  return DEFAULT_PAGE_SIZE
}

export const useMoviesStore = defineStore('movies', () => {
  const items = ref<MovieSummary[]>([])
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(loadSavedPageSize())
  const totalPages = ref(1)
  const counts = ref<MovieCounts>({ all: 0, watched: 0, unwatched: 0 })
  const search = ref('')
  const statusFilter = ref<MovieStatusFilter>('all')
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchMovies(): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const { data } = await api.get<MovieListResponse>('/movies', {
        params: {
          search: search.value.trim() || undefined,
          status: statusFilter.value,
          page: page.value,
          page_size: pageSize.value,
        },
      })
      items.value = data.items
      total.value = data.total
      page.value = data.page
      pageSize.value = data.page_size
      totalPages.value = data.total_pages
      counts.value = data.counts
    } catch (err: unknown) {
      error.value = err instanceof Error ? err.message : 'Failed to load movies'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function setFilter(filter: MovieStatusFilter): Promise<void> {
    statusFilter.value = filter
    page.value = 1
    await fetchMovies()
  }

  async function setSearch(query: string): Promise<void> {
    search.value = query
    page.value = 1
    await fetchMovies()
  }

  async function setPage(nextPage: number): Promise<void> {
    if (nextPage < 1 || nextPage > totalPages.value) return
    page.value = nextPage
    await fetchMovies()
  }

  async function setPageSize(nextSize: number): Promise<void> {
    const clamped = Math.max(1, Math.min(100, Math.round(nextSize)))
    pageSize.value = clamped
    page.value = 1
    try {
      window.localStorage.setItem(PAGE_SIZE_KEY, String(clamped))
    } catch {
      // ignore storage errors
    }
    await fetchMovies()
  }

  async function toggleWatched(movieId: number): Promise<WatchToggleResponse> {
    const { data } = await api.post<WatchToggleResponse>(`/movies/${movieId}/watch`, {})
    const target = items.value.find((m) => m.id === movieId)
    if (target) {
      const prevWatched = target.my_watched
      target.my_watched = data.watched
      target.watched_by = data.watched_by
      if (prevWatched !== data.watched) {
        if (data.watched) {
          counts.value.watched += 1
          counts.value.unwatched = Math.max(0, counts.value.unwatched - 1)
        } else {
          counts.value.watched = Math.max(0, counts.value.watched - 1)
          counts.value.unwatched += 1
        }
      }
      // If viewing a filtered tab, refresh so rows stay consistent
      if (statusFilter.value !== 'all') {
        await fetchMovies()
      }
    }
    return data
  }

  async function addManualMovie(payload: MovieCreatePayload): Promise<MovieDetail> {
    const { data } = await api.post<MovieDetail>('/movies', payload)
    await fetchMovies()
    return data
  }

  async function importTMDBMovie(tmdbId: number): Promise<MovieDetail> {
    const { data } = await api.post<MovieDetail>('/movies/tmdb/import', { tmdb_id: tmdbId })
    await fetchMovies()
    return data
  }

  async function deleteMovie(movieId: number): Promise<void> {
    await api.delete(`/movies/${movieId}`)
    await fetchMovies()
  }

  function reset() {
    items.value = []
    total.value = 0
    page.value = 1
    totalPages.value = 1
    counts.value = { all: 0, watched: 0, unwatched: 0 }
    search.value = ''
    statusFilter.value = 'all'
    error.value = null
  }

  return {
    items,
    total,
    page,
    pageSize,
    totalPages,
    counts,
    search,
    statusFilter,
    loading,
    error,
    fetchMovies,
    setFilter,
    setSearch,
    setPage,
    setPageSize,
    toggleWatched,
    addManualMovie,
    importTMDBMovie,
    deleteMovie,
    reset,
  }
})
