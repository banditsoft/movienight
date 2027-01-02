<template>
  <section
    v-if="groupsStore.activeGroup"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-4"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Movie List Export &amp; Import</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Export or import movies for <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>
        without affecting members, ratings, reviews, or other groups. Duplicate titles are skipped automatically.
      </p>
    </div>

    <div class="flex flex-wrap items-center gap-3">
      <button
        type="button"
        :disabled="moviesTransferBusy"
        class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        @click="exportMoviesList"
      >
        <Download class="h-4 w-4" />
        <span>{{ exportingMovies ? 'Exporting...' : 'Export Movies (.json)' }}</span>
      </button>

      <label
        class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold cursor-pointer"
        :class="{ 'opacity-50 pointer-events-none': moviesTransferBusy }"
      >
        <Upload class="h-4 w-4" />
        <span>{{ importingMovies ? 'Importing...' : 'Import Movies (.json)' }}</span>
        <input
          ref="moviesFileInput"
          type="file"
          accept=".json,application/json"
          class="sr-only"
          :disabled="moviesTransferBusy"
          @change="onMoviesFileSelected"
        />
      </label>
    </div>

    <div
      v-if="selectedMoviesFile"
      class="rounded-xl bg-brand-500/10 border border-brand-500/30 p-4 space-y-3"
    >
      <div class="text-sm text-slate-100">
        Ready to import <span class="font-semibold">{{ selectedMoviesFile.name }}</span> into
        <span class="font-semibold">{{ groupsStore.activeGroup.name }}</span>. Duplicate titles will be skipped.
      </div>
      <div class="flex flex-wrap gap-2">
        <button
          type="button"
          :disabled="moviesTransferBusy"
          class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold disabled:opacity-50"
          @click="confirmImportMovies"
        >
          {{ importingMovies ? 'Importing...' : 'Confirm Import' }}
        </button>
        <button
          type="button"
          :disabled="moviesTransferBusy"
          class="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-slate-200 text-xs font-semibold disabled:opacity-50"
          @click="clearSelectedMoviesFile"
        >
          Cancel
        </button>
      </div>
    </div>

    <div
      v-if="lastMoviesImportResult"
      class="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-xs text-emerald-100 space-y-1.5"
    >
      <p class="font-medium">
        Imported {{ lastMoviesImportResult.imported_count }} movie{{ lastMoviesImportResult.imported_count === 1 ? '' : 's' }}.
        Skipped {{ lastMoviesImportResult.skipped_count }} duplicate{{ lastMoviesImportResult.skipped_count === 1 ? '' : 's' }}.
      </p>
      <p
        v-if="lastMoviesImportResult.skipped_titles.length > 0"
        class="text-emerald-200/80"
      >
        Skipped: {{ lastMoviesImportResult.skipped_titles.join(', ') }}
      </p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { Download, Upload } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useGroupsStore } from '@/stores/groups'
import { useMoviesStore } from '@/stores/movies'
import { useToastStore } from '@/stores/toast'

interface MoviesImportResult {
  message: string
  imported_count: number
  skipped_count: number
  total_in_file: number
  skipped_titles: string[]
}

const groupsStore = useGroupsStore()
const moviesStore = useMoviesStore()
const toast = useToastStore()

const exportingMovies = ref(false)
const importingMovies = ref(false)
const moviesTransferBusy = computed(() => exportingMovies.value || importingMovies.value)
const selectedMoviesFile = ref<File | null>(null)
const moviesFileInput = ref<HTMLInputElement | null>(null)
const lastMoviesImportResult = ref<MoviesImportResult | null>(null)

function onMoviesFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  selectedMoviesFile.value = file
  if (file) {
    lastMoviesImportResult.value = null
  }
}

function clearSelectedMoviesFile() {
  selectedMoviesFile.value = null
  if (moviesFileInput.value) {
    moviesFileInput.value.value = ''
  }
}

async function exportMoviesList() {
  exportingMovies.value = true
  try {
    const response = await api.get<Blob>('/admin/backup/movies/export', { responseType: 'blob' })
    const disposition = response.headers['content-disposition'] as string | undefined
    const match = disposition?.match(/filename="?([^"]+)"?/)
    const filename = match?.[1] || `movienight-movies-${new Date().toISOString().slice(0, 10)}.json`

    const url = window.URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    toast.success('Movie list exported')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to export movie list'))
  } finally {
    exportingMovies.value = false
  }
}

async function confirmImportMovies() {
  if (!selectedMoviesFile.value) return
  importingMovies.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedMoviesFile.value)
    const { data } = await api.post<MoviesImportResult>(
      '/admin/backup/movies/import',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } },
    )
    clearSelectedMoviesFile()
    lastMoviesImportResult.value = data
    toast.success(data.message)
    moviesStore.fetchMovies().catch(() => {})
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to import movie list'))
  } finally {
    importingMovies.value = false
  }
}
</script>
