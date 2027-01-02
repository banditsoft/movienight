<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm"
      @click.self="$emit('close')"
    >
      <div class="w-full max-w-2xl rounded-2xl bg-navy-900 border border-navy-700 shadow-2xl overflow-hidden flex flex-col max-h-[85vh]">
        <!-- Header -->
        <div class="px-6 py-4 border-b border-navy-700/80 flex items-center justify-between">
          <div>
            <h2 class="text-lg font-bold text-white">Suggest a Film</h2>
            <p class="text-xs text-slate-400">Search TMDB or enter a film manually to suggest it to the group watchlist.</p>
          </div>
          <button
            type="button"
            class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800"
            @click="$emit('close')"
          >
            <X class="h-5 w-5" />
          </button>
        </div>

        <!-- Tabs -->
        <div class="px-6 pt-3 flex gap-2 border-b border-navy-800">
          <button
            type="button"
            class="px-4 py-2 text-sm font-medium rounded-t-lg border-b-2 transition-colors"
            :class="tab === 'tmdb' ? 'border-brand-500 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'"
            @click="tab = 'tmdb'"
          >
            Search TMDB
          </button>
          <button
            type="button"
            class="px-4 py-2 text-sm font-medium rounded-t-lg border-b-2 transition-colors"
            :class="tab === 'manual' ? 'border-brand-500 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'"
            @click="tab = 'manual'"
          >
            Manual Entry
          </button>
        </div>

        <!-- Body -->
        <div class="p-6 overflow-y-auto flex-1">
          <!-- TMDB Search -->
          <div v-if="tab === 'tmdb'" class="space-y-4">
            <form class="flex gap-2" @submit.prevent="runSearch">
              <div class="relative flex-1">
                <Search class="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  v-model="query"
                  type="text"
                  placeholder="Search for a movie title (e.g. Dune, Inception)..."
                  class="w-full bg-navy-850 border border-navy-700 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <button
                type="submit"
                :disabled="searching || !query.trim()"
                class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50 transition-colors"
              >
                {{ searching ? 'Searching...' : 'Search' }}
              </button>
            </form>

            <div
              v-if="tmdbMessage"
              class="rounded-xl bg-amber-500/10 border border-amber-500/30 px-4 py-3 text-sm text-amber-200"
            >
              {{ tmdbMessage }}
              <button
                type="button"
                class="ml-2 underline font-medium text-amber-100"
                @click="tab = 'manual'"
              >
                Switch to Manual Entry
              </button>
            </div>

            <div v-if="searchError" class="rounded-xl bg-red-500/10 border border-red-500/30 px-4 py-3 text-sm text-red-200">
              {{ searchError }}
            </div>

            <div v-if="results.length > 0" class="space-y-2.5">
              <div
                v-for="item in results"
                :key="item.tmdb_id"
                class="flex items-center gap-4 p-3 rounded-xl bg-navy-850 border border-navy-700/70"
              >
                <div class="h-16 w-11 shrink-0 rounded-md overflow-hidden bg-navy-800 flex items-center justify-center">
                  <img
                    v-if="item.poster_url"
                    :src="item.poster_url"
                    :alt="item.title"
                    class="h-full w-full object-cover"
                  />
                  <Film v-else class="h-4 w-4 text-slate-500" />
                </div>
                <div class="flex-1 min-w-0">
                  <div class="font-semibold text-white text-sm truncate">
                    {{ item.title }}
                    <span v-if="item.release_year" class="text-slate-400 font-normal">({{ item.release_year }})</span>
                  </div>
                  <p v-if="item.overview" class="text-xs text-slate-400 line-clamp-2 mt-0.5">{{ item.overview }}</p>
                  <div v-if="item.tmdb_rating" class="text-xs text-amber-400 mt-1">TMDB ★ {{ item.tmdb_rating }}</div>
                </div>
                <button
                  v-if="!item.already_added"
                  type="button"
                  :disabled="importingId === item.tmdb_id"
                  class="shrink-0 px-3.5 py-2 rounded-lg bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold disabled:opacity-50"
                  @click="importMovie(item.tmdb_id)"
                >
                  {{ importingId === item.tmdb_id ? 'Suggesting...' : 'Suggest' }}
                </button>
                <span v-else class="shrink-0 px-3 py-1.5 rounded-lg bg-emerald-500/15 text-emerald-300 text-xs font-medium">
                  On list
                </span>
              </div>
            </div>

            <div v-else-if="hasSearched && !searching && !tmdbMessage" class="text-center py-8 text-sm text-slate-400">
              No matching movies found on TMDB.
            </div>
          </div>

          <!-- Manual Entry -->
          <form v-else class="space-y-4" @submit.prevent="submitManual">
            <div>
              <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie Title *</label>
              <input
                v-model="manual.title"
                required
                type="text"
                placeholder="e.g. Dune: Part Two"
                class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>

            <div class="grid grid-cols-2 gap-4">
              <div>
                <label class="block text-xs font-medium text-slate-300 mb-1.5">Release Year</label>
                <input
                  v-model.number="manual.release_year"
                  type="number"
                  min="1888"
                  max="2100"
                  placeholder="2024"
                  class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-300 mb-1.5">Runtime (mins)</label>
                <input
                  v-model.number="manual.runtime"
                  type="number"
                  min="1"
                  max="2000"
                  placeholder="166"
                  class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
            </div>

            <div>
              <label class="block text-xs font-medium text-slate-300 mb-1.5">Genres (comma-separated)</label>
              <input
                v-model="manualGenres"
                type="text"
                placeholder="Sci-Fi, Adventure, Drama"
                class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>

            <div>
              <label class="block text-xs font-medium text-slate-300 mb-1.5">Poster URL</label>
              <input
                v-model="manual.poster_url"
                type="url"
                placeholder="https://..."
                class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>

            <div>
              <label class="block text-xs font-medium text-slate-300 mb-1.5">Synopsis</label>
              <textarea
                v-model="manual.overview"
                rows="3"
                placeholder="Short plot summary..."
                class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
              />
            </div>

            <div class="flex justify-end gap-2.5 pt-2">
              <button
                type="button"
                class="px-4 py-2 rounded-xl border border-navy-700 text-sm text-slate-300 hover:bg-navy-800"
                @click="$emit('close')"
              >
                Cancel
              </button>
              <button
                type="submit"
                :disabled="savingManual || !manual.title.trim()"
                class="px-5 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
              >
                {{ savingManual ? 'Suggesting...' : 'Suggest a Film' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { Film, Search, X } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useMoviesStore } from '@/stores/movies'
import { useToastStore } from '@/stores/toast'
import type { TMDBSearchResponse, TMDBSearchResult } from '@/types'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{
  (e: 'close'): void
  (e: 'added', movieId: number): void
}>()

const moviesStore = useMoviesStore()
const toast = useToastStore()

const tab = ref<'tmdb' | 'manual'>('tmdb')
const query = ref('')
const results = ref<TMDBSearchResult[]>([])
const searching = ref(false)
const hasSearched = ref(false)
const tmdbMessage = ref<string | null>(null)
const searchError = ref<string | null>(null)
const importingId = ref<number | null>(null)

const manual = reactive({
  title: '',
  release_year: null as number | null,
  runtime: null as number | null,
  poster_url: '',
  overview: '',
})
const manualGenres = ref('')
const savingManual = ref(false)

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      tmdbMessage.value = null
      searchError.value = null
    }
  }
)

async function runSearch() {
  if (!query.value.trim()) return
  searching.value = true
  hasSearched.value = true
  searchError.value = null
  tmdbMessage.value = null
  try {
    const { data } = await api.get<TMDBSearchResponse>('/movies/tmdb/search', {
      params: { query: query.value.trim() },
    })
    if (!data.configured) {
      tmdbMessage.value = data.message || 'TMDB API key is not configured.'
      results.value = []
      return
    }
    results.value = data.results
  } catch (err) {
    searchError.value = extractApiError(err, 'TMDB search failed')
  } finally {
    searching.value = false
  }
}

async function importMovie(tmdbId: number) {
  importingId.value = tmdbId
  try {
    const created = await moviesStore.importTMDBMovie(tmdbId)
    const match = results.value.find((r) => r.tmdb_id === tmdbId)
    if (match) match.already_added = true
    toast.success(`Suggested "${created.title}" to the watchlist`)
    emit('added', created.id)
  } catch (err) {
    toast.error(extractApiError(err, 'Could not suggest movie'))
  } finally {
    importingId.value = null
  }
}

async function submitManual() {
  if (!manual.title.trim()) return
  savingManual.value = true
  try {
    const genres = manualGenres.value
      .split(',')
      .map((g) => g.trim())
      .filter(Boolean)
    const created = await moviesStore.addManualMovie({
      title: manual.title.trim(),
      release_year: manual.release_year || null,
      runtime: manual.runtime || null,
      poster_url: manual.poster_url.trim() || null,
      overview: manual.overview.trim() || null,
      genres,
    })
    toast.success(`Suggested "${created.title}" to the watchlist`)
    manual.title = ''
    manual.release_year = null
    manual.runtime = null
    manual.poster_url = ''
    manual.overview = ''
    manualGenres.value = ''
    emit('added', created.id)
    emit('close')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not suggest movie'))
  } finally {
    savingManual.value = false
  }
}
</script>
