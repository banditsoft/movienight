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
            <h2 class="text-lg font-bold text-white">Edit Movie</h2>
            <p class="text-xs text-slate-400">Update movie metadata (admin only).</p>
          </div>
          <button
            type="button"
            class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800"
            @click="$emit('close')"
          >
            <X class="h-5 w-5" />
          </button>
        </div>

        <!-- Body -->
        <form class="p-6 overflow-y-auto flex-1 space-y-4" @submit.prevent="submitEdit">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie Title *</label>
            <input
              v-model="form.title"
              required
              maxlength="255"
              type="text"
              placeholder="e.g. Dune: Part Two"
              class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-xs font-medium text-slate-300 mb-1.5">Release Year</label>
              <input
                v-model="form.release_year"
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
                v-model="form.runtime"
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
              v-model="genresInput"
              type="text"
              placeholder="Sci-Fi, Adventure, Drama"
              class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Poster URL</label>
            <input
              v-model="form.poster_url"
              type="url"
              maxlength="500"
              placeholder="https://..."
              class="w-full bg-navy-850 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Synopsis</label>
            <textarea
              v-model="form.overview"
              rows="4"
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
              :disabled="saving || !form.title.trim()"
              class="px-5 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
            >
              {{ saving ? 'Saving...' : 'Save Changes' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useToastStore } from '@/stores/toast'
import type { MovieDetail } from '@/types'

const props = defineProps<{
  open: boolean
  movie: MovieDetail | null
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'updated', movie: MovieDetail): void
}>()

const toast = useToastStore()

const form = reactive({
  title: '',
  release_year: '' as string | number,
  runtime: '' as string | number,
  poster_url: '',
  overview: '',
})
const genresInput = ref('')
const saving = ref(false)

function hydrateForm() {
  if (!props.movie) return
  form.title = props.movie.title
  form.release_year = props.movie.release_year ?? ''
  form.runtime = props.movie.runtime ?? ''
  form.poster_url = props.movie.poster_url ?? ''
  form.overview = props.movie.overview ?? ''
  genresInput.value = props.movie.genres.join(', ')
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) hydrateForm()
  }
)

function parseOptionalInt(value: string | number): number | null {
  if (value === '' || value === null || value === undefined) return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

async function submitEdit() {
  if (!props.movie || !form.title.trim()) return
  saving.value = true
  try {
    const genres = genresInput.value
      .split(',')
      .map((g) => g.trim())
      .filter(Boolean)
    const { data } = await api.put<MovieDetail>(`/movies/${props.movie.id}`, {
      title: form.title.trim(),
      release_year: parseOptionalInt(form.release_year),
      runtime: parseOptionalInt(form.runtime),
      poster_url: form.poster_url.trim() || null,
      overview: form.overview.trim() || null,
      genres,
    })
    toast.success('Movie updated')
    emit('updated', data)
    emit('close')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not update movie'))
  } finally {
    saving.value = false
  }
}
</script>
