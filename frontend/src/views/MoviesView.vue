<template>
  <div class="space-y-6">
    <!-- Header matching docs/design/concept.png -->
    <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
      <div>
        <h1 class="text-3xl font-bold tracking-tight text-white">{{ configStore.movieListHeading }}</h1>
        <p class="text-slate-300 mt-1 text-[15px]">Add, track and see who has watched what!</p>
      </div>
      <button
        type="button"
        class="inline-flex items-center justify-center gap-2 rounded-xl bg-brand-500 hover:bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/25 transition-colors shrink-0"
        @click="addModalOpen = true"
      >
        <Plus class="h-4 w-4 stroke-[2.5]" />
        Add Movie
      </button>
    </div>

    <!-- Search + Segmented Filter Pills -->
    <div class="flex flex-col md:flex-row md:items-center gap-3">
      <div class="relative flex-1">
        <Search class="h-4 w-4 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          v-model="searchInput"
          type="text"
          placeholder="Search movies, genres, or member..."
          class="w-full rounded-xl bg-navy-850 border border-navy-700/80 pl-11 pr-4 py-2.5 text-sm text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
      </div>

      <div class="flex items-center gap-2 shrink-0">
        <button
          v-for="tab in filterTabs"
          :key="tab.id"
          type="button"
          class="px-4 py-2.5 rounded-xl text-sm font-medium transition-colors whitespace-nowrap"
          :class="moviesStore.statusFilter === tab.id
            ? 'bg-brand-500 text-white shadow-md shadow-brand-600/25'
            : 'bg-navy-850 border border-navy-700/80 text-slate-200 hover:bg-navy-800'"
          @click="moviesStore.setFilter(tab.id)"
        >
          {{ tab.label }} ({{ tab.count }})
        </button>
      </div>
    </div>

    <!-- Table Card -->
    <div class="rounded-2xl bg-navy-850/90 border border-navy-700/70 overflow-hidden shadow-xl">
      <div v-if="moviesStore.loading && moviesStore.items.length === 0" class="py-16 flex justify-center">
        <div class="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
      </div>

      <div v-else-if="moviesStore.error" class="p-8 text-center">
        <p class="text-red-300 text-sm mb-3">{{ moviesStore.error }}</p>
        <button
          type="button"
          class="px-4 py-2 rounded-lg bg-navy-800 hover:bg-navy-700 text-sm text-white"
          @click="load"
        >
          Retry
        </button>
      </div>

      <div v-else-if="moviesStore.items.length > 0" class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-navy-800/70 border-b border-navy-700/80 text-xs font-semibold text-slate-200 tracking-wide">
              <th class="px-5 py-3.5">Movie</th>
              <th class="px-5 py-3.5 hidden sm:table-cell">Added By</th>
              <th class="px-5 py-3.5 hidden md:table-cell">Watched By</th>
              <th class="px-5 py-3.5 text-right sm:text-left">Status</th>
            </tr>
          </thead>
          <tbody>
            <MovieTableRow
              v-for="movie in moviesStore.items"
              :key="movie.id"
              :movie="movie"
              :toggling="togglingId === movie.id"
              @open="(id) => router.push(`/movies/${id}`)"
              @toggle-watch="handleToggleWatch"
            />
          </tbody>
        </table>
      </div>

      <div v-else class="py-16 px-6 text-center">
        <Film class="h-10 w-10 text-slate-600 mx-auto mb-3" />
        <p class="text-slate-200 font-medium">No movies match your view</p>
        <p class="text-slate-400 text-sm mt-1">
          {{ moviesStore.search ? 'Try clearing your search filter.' : 'Click "+ Add Movie" to start the shared club list.' }}
        </p>
      </div>
    </div>

    <!-- Pagination Footer -->
    <div v-if="moviesStore.total > 0" class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pt-1">
      <p class="text-sm text-slate-400">
        Showing {{ rangeStart }}–{{ rangeEnd }} of {{ moviesStore.total }} movies
      </p>

      <div class="flex items-center gap-1.5">
        <button
          type="button"
          :disabled="moviesStore.page <= 1"
          class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-navy-850 border border-navy-700/80 text-sm text-slate-300 hover:bg-navy-800 disabled:opacity-40 disabled:cursor-not-allowed"
          @click="moviesStore.setPage(moviesStore.page - 1)"
        >
          <ChevronLeft class="h-4 w-4" />
          Previous
        </button>

        <button
          v-for="pageNum in visiblePages"
          :key="pageNum"
          type="button"
          class="min-w-[36px] h-9 rounded-lg text-sm font-medium transition-colors"
          :class="pageNum === moviesStore.page
            ? 'bg-brand-500 text-white shadow-sm shadow-brand-600/30'
            : 'bg-navy-850 border border-navy-700/80 text-slate-300 hover:bg-navy-800'"
          @click="moviesStore.setPage(pageNum)"
        >
          {{ pageNum }}
        </button>

        <button
          type="button"
          :disabled="moviesStore.page >= moviesStore.totalPages"
          class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-navy-850 border border-navy-700/80 text-sm text-slate-300 hover:bg-navy-800 disabled:opacity-40 disabled:cursor-not-allowed"
          @click="moviesStore.setPage(moviesStore.page + 1)"
        >
          Next
          <ChevronRight class="h-4 w-4" />
        </button>
      </div>
    </div>

    <AddMovieModal
      :open="addModalOpen"
      @close="addModalOpen = false"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ChevronLeft, ChevronRight, Film, Plus, Search } from 'lucide-vue-next'
import AddMovieModal from '@/components/AddMovieModal.vue'
import MovieTableRow from '@/components/MovieTableRow.vue'
import { extractApiError } from '@/services/api'
import { useConfigStore } from '@/stores/config'
import { useMoviesStore, type MovieStatusFilter } from '@/stores/movies'
import { useToastStore } from '@/stores/toast'

const router = useRouter()
const configStore = useConfigStore()
const moviesStore = useMoviesStore()
const toast = useToastStore()

const addModalOpen = ref(false)
const togglingId = ref<number | null>(null)
const searchInput = ref(moviesStore.search)
let debounceTimer: number | null = null

const filterTabs = computed<{ id: MovieStatusFilter; label: string; count: number }[]>(() => [
  { id: 'all', label: 'All', count: moviesStore.counts.all },
  { id: 'watched', label: 'Watched', count: moviesStore.counts.watched },
  { id: 'unwatched', label: 'Unwatched', count: moviesStore.counts.unwatched },
])

const rangeStart = computed(() =>
  moviesStore.total === 0 ? 0 : (moviesStore.page - 1) * moviesStore.pageSize + 1
)
const rangeEnd = computed(() =>
  Math.min(moviesStore.total, moviesStore.page * moviesStore.pageSize)
)

const visiblePages = computed(() => {
  const total = moviesStore.totalPages
  const current = moviesStore.page
  const start = Math.max(1, current - 2)
  const end = Math.min(total, start + 4)
  const pages: number[] = []
  for (let p = Math.max(1, end - 4); p <= end; p++) {
    pages.push(p)
  }
  return pages
})

watch(searchInput, (val) => {
  if (debounceTimer !== null) window.clearTimeout(debounceTimer)
  debounceTimer = window.setTimeout(() => {
    moviesStore.setSearch(val).catch(() => {})
  }, 250)
})

async function load() {
  try {
    await moviesStore.fetchMovies()
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to load movies'))
  }
}

async function handleToggleWatch(movieId: number) {
  togglingId.value = movieId
  try {
    const res = await moviesStore.toggleWatched(movieId)
    toast.success(res.watched ? 'Marked as watched' : 'Marked as not watched')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not update watch status'))
  } finally {
    togglingId.value = null
  }
}

onMounted(() => {
  load()
})

onUnmounted(() => {
  if (debounceTimer !== null) window.clearTimeout(debounceTimer)
})
</script>
