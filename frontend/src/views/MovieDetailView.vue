<template>
  <div class="space-y-6">
    <!-- Top Back Navigation -->
    <div class="flex items-center justify-between">
      <router-link
        to="/movies"
        class="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white transition-colors"
      >
        <ArrowLeft class="h-4 w-4" />
        Back to Shared Movie List
      </router-link>

      <div v-if="movie && (groupsStore.isGroupAdmin || canDeleteMovie)" class="flex items-center gap-2">
        <button
          v-if="groupsStore.isGroupAdmin"
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium text-slate-200 border border-navy-700 bg-navy-850 hover:bg-navy-800 hover:text-white"
          @click="showEditModal = true"
        >
          <Pencil class="h-3.5 w-3.5" />
          Edit Movie
        </button>

        <button
          v-if="canDeleteMovie"
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium text-rose-300 border border-rose-500/30 bg-rose-500/10 hover:bg-rose-500/20"
          @click="handleDeleteMovie"
        >
          <Trash2 class="h-3.5 w-3.5" />
          Delete Movie
        </button>
      </div>
    </div>

    <div v-if="loading" class="py-20 flex justify-center">
      <div class="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <div v-else-if="error" class="rounded-2xl bg-navy-850 border border-navy-700 p-10 text-center">
      <p class="text-rose-300 mb-4">{{ error }}</p>
      <router-link to="/movies" class="text-sm text-brand-500 hover:underline">Return to movies</router-link>
    </div>

    <template v-else-if="movie">
      <!-- Hero Movie Info Card -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 shadow-xl">
        <div class="flex flex-col md:flex-row gap-6">
          <div class="w-40 sm:w-48 shrink-0 aspect-[2/3] rounded-xl overflow-hidden bg-navy-800 border border-navy-700 flex items-center justify-center mx-auto md:mx-0">
            <img
              v-if="movie.poster_url"
              :src="movie.poster_url"
              :alt="movie.title"
              class="h-full w-full object-cover"
            />
            <Film v-else class="h-10 w-10 text-slate-600" />
          </div>

          <div class="flex-1 space-y-4 min-w-0">
            <div>
              <h1 class="text-3xl font-bold text-white leading-tight">
                {{ movie.title }}
                <span v-if="movie.release_year" class="text-slate-400 font-normal">({{ movie.release_year }})</span>
              </h1>
              <div class="flex flex-wrap items-center gap-3 mt-2 text-sm text-slate-300">
                <span v-if="movie.runtime">{{ formatRuntime(movie.runtime) }}</span>
                <span v-if="movie.tmdb_rating" class="text-amber-400 font-medium">
                  TMDB ★ {{ movie.tmdb_rating }}/10
                </span>
                <a
                  v-if="movie.imdb_id"
                  :href="`https://www.imdb.com/title/${movie.imdb_id}/`"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="text-brand-500 hover:underline inline-flex items-center gap-1"
                >
                  IMDb
                  <ExternalLink class="h-3.5 w-3.5" />
                </a>
              </div>
              <div v-if="movie.genres.length > 0" class="flex flex-wrap gap-1.5 mt-3">
                <span
                  v-for="genre in movie.genres"
                  :key="genre"
                  class="px-2.5 py-0.5 rounded-full bg-navy-800 border border-navy-700 text-xs text-slate-300"
                >
                  {{ genre }}
                </span>
              </div>
            </div>

            <p v-if="movie.overview" class="text-sm text-slate-300 leading-relaxed">
              {{ movie.overview }}
            </p>

            <!-- Added By & Watched By -->
            <div class="flex flex-wrap items-center gap-6 pt-2 text-sm">
              <div class="flex items-center gap-2">
                <span class="text-slate-400">Added by</span>
                <UserAvatar :name="movie.added_by.display_name" :color="movie.added_by.avatar_color" size="xs" />
                <span class="text-slate-100 font-medium">{{ movie.added_by.display_name }}</span>
              </div>

              <div class="flex items-center gap-2">
                <span class="text-slate-400">Watched by</span>
                <AvatarGroup :users="movie.watched_by" :max="4" />
              </div>
            </div>

            <!-- Action buttons -->
            <div class="flex flex-wrap items-center gap-3 pt-2">
              <button
                type="button"
                class="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition-colors"
                :class="movie.my_watched
                  ? 'bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/30'
                  : 'bg-brand-500 hover:bg-brand-600 text-white'"
                @click="handleToggleWatch"
              >
                <Check v-if="movie.my_watched" class="h-4 w-4 stroke-[2.5]" />
                <Circle v-else class="h-4 w-4" />
                {{ movie.my_watched ? 'Watched' : 'Mark as Watched' }}
              </button>

              <button
                type="button"
                class="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium border transition-colors"
                :class="movie.my_skipped
                  ? 'bg-rose-500/15 border-rose-500/40 text-rose-300 hover:bg-rose-500/25'
                  : 'bg-navy-800 border-navy-700 text-slate-300 hover:text-white hover:bg-navy-750'"
                @click="showSkipForm = !showSkipForm"
              >
                <SkipForward class="h-4 w-4" />
                {{ movie.my_skipped ? 'Skipped' : 'Skip Movie' }}
              </button>
            </div>

            <!-- Skip reason form -->
            <form
              v-if="showSkipForm"
              class="rounded-xl bg-navy-900 border border-navy-700 p-4 space-y-3 max-w-lg"
              @submit.prevent="saveSkip"
            >
              <label class="block text-xs font-medium text-slate-300">
                Optional skip reason (max 140 chars)
              </label>
              <input
                v-model="skipReason"
                maxlength="140"
                type="text"
                placeholder="Not in the mood for horror tonight..."
                class="w-full rounded-lg bg-navy-850 border border-navy-700 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              <div class="flex items-center justify-between">
                <button
                  v-if="movie.my_skipped"
                  type="button"
                  class="text-xs text-rose-300 hover:underline"
                  @click="removeSkip"
                >
                  Remove skip
                </button>
                <span v-else />
                <div class="flex gap-2">
                  <button
                    type="button"
                    class="px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:text-white"
                    @click="showSkipForm = false"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    class="px-3.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold"
                  >
                    Save Skip
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      </section>

      <!-- Ratings & Blind Reveal Section (1-10 IMDb style) -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 class="text-xl font-bold text-white">Club Ratings (1–10)</h2>
            <p class="text-xs text-slate-400 mt-0.5">
              Blind ratings enabled: submit your score to reveal everyone else's ratings.
            </p>
          </div>

          <div v-if="ratingsData?.ratings_revealed && ratingsData.average_rating !== null" class="flex items-center gap-2 rounded-xl bg-amber-500/10 border border-amber-500/30 px-4 py-2">
            <Star class="h-5 w-5 text-amber-400 fill-amber-400" />
            <span class="text-xl font-bold text-white">{{ ratingsData.average_rating }}</span>
            <span class="text-xs text-slate-400">/ 10 avg ({{ ratingsData.rating_count }})</span>
          </div>
          <div v-else-if="ratingsData && ratingsData.rating_count > 0" class="inline-flex items-center gap-1.5 rounded-xl bg-navy-800 border border-navy-700 px-3.5 py-2 text-xs text-slate-300">
            <EyeOff class="h-4 w-4 text-slate-400" />
            {{ ratingsData.rating_count }} member rating{{ ratingsData.rating_count === 1 ? '' : 's' }} hidden until you rate
          </div>
        </div>

        <!-- 1-10 Rating Picker -->
        <div class="space-y-2">
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="score in 10"
              :key="score"
              type="button"
              class="h-10 w-10 rounded-xl text-sm font-bold border transition-all"
              :class="ratingsData?.viewer_rating === score
                ? 'bg-amber-400 border-amber-300 text-navy-950 shadow-md shadow-amber-500/20'
                : 'bg-navy-900 border-navy-700 text-slate-200 hover:border-brand-500 hover:text-white'"
              @click="submitRating(score)"
            >
              {{ score }}
            </button>
          </div>
          <div v-if="ratingsData?.viewer_has_rated" class="flex items-center gap-3 text-xs text-slate-400">
            <span>Your rating: <strong class="text-amber-400">{{ ratingsData.viewer_rating }}/10</strong></span>
            <button type="button" class="text-rose-300 hover:underline" @click="removeRating">
              Clear rating
            </button>
          </div>
        </div>

        <!-- Member ratings list -->
        <div v-if="ratingsData && ratingsData.ratings.length > 0" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
          <div
            v-for="entry in ratingsData.ratings"
            :key="entry.user.id"
            class="flex items-center justify-between gap-3 rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3"
          >
            <div class="flex items-center gap-2.5 min-w-0">
              <UserAvatar :name="entry.user.display_name" :color="entry.user.avatar_color" size="sm" />
              <div class="min-w-0">
                <div class="text-sm font-medium text-white truncate">
                  {{ entry.user.display_name }}
                  <span v-if="entry.is_me" class="text-xs text-slate-400">(you)</span>
                </div>
                <div class="text-[11px] text-slate-500">{{ formatRelativeTime(entry.updated_at) }}</div>
              </div>
            </div>
            <div v-if="!entry.blind_locked && entry.rating_value !== null" class="text-base font-bold text-amber-400 shrink-0">
              ★ {{ entry.rating_value }}
            </div>
            <div v-else class="inline-flex items-center gap-1 text-xs text-slate-500 shrink-0">
              <Lock class="h-3.5 w-3.5" />
              Hidden
            </div>
          </div>
        </div>
      </section>

      <!-- Short Reviews (140 chars) -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
        <h2 class="text-xl font-bold text-white">Short Reviews</h2>

        <!-- Review composer (only if user hasn't reviewed yet or is editing) -->
        <form
          v-if="!myReview || editingReview"
          class="space-y-3 rounded-xl bg-navy-900 border border-navy-700/70 p-4"
          @submit.prevent="submitReview"
        >
          <textarea
            v-model="reviewText"
            rows="2"
            maxlength="140"
            placeholder="Share a quick take (140 characters max)..."
            class="w-full rounded-lg bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
          />
          <div class="flex items-center justify-between">
            <span class="text-xs" :class="reviewText.length > 130 ? 'text-amber-400' : 'text-slate-500'">
              {{ reviewText.length }}/140
            </span>
            <div class="flex gap-2">
              <button
                v-if="editingReview"
                type="button"
                class="px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:text-white"
                @click="cancelEditReview"
              >
                Cancel
              </button>
              <button
                type="submit"
                :disabled="!reviewText.trim()"
                class="px-4 py-1.5 rounded-lg bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold disabled:opacity-50"
              >
                {{ editingReview ? 'Update Review' : 'Post Review' }}
              </button>
            </div>
          </div>
        </form>

        <div v-if="reviews.length > 0" class="space-y-3">
          <div
            v-for="review in reviews"
            :key="review.id"
            class="rounded-xl bg-navy-900 border border-navy-700/70 p-4 flex gap-3"
          >
            <UserAvatar :name="review.user.display_name" :color="review.user.avatar_color" size="sm" />
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-2">
                  <span class="text-sm font-semibold text-white">{{ review.user.display_name }}</span>
                  <span class="text-xs text-slate-500">{{ formatRelativeTime(review.updated_at) }}</span>
                </div>
                <div v-if="review.is_me || groupsStore.isGroupAdmin" class="flex items-center gap-2 text-xs">
                  <button
                    v-if="review.is_me"
                    type="button"
                    class="text-slate-400 hover:text-white"
                    @click="startEditReview(review)"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="text-rose-400 hover:text-rose-300"
                    @click="deleteReview(review.id)"
                  >
                    Delete
                  </button>
                </div>
              </div>
              <p class="text-sm text-slate-200 mt-1 break-words">{{ review.review_text }}</p>
            </div>
          </div>
        </div>
        <p v-else class="text-sm text-slate-400">No reviews yet. Be the first to share a short take!</p>
      </section>

      <!-- Skip Logs -->
      <section v-if="skips.length > 0" class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
        <h2 class="text-lg font-bold text-white">Skipped By</h2>
        <div class="space-y-2.5">
          <div
            v-for="skip in skips"
            :key="skip.id"
            class="flex items-center gap-3 rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3"
          >
            <UserAvatar :name="skip.user.display_name" :color="skip.user.avatar_color" size="sm" />
            <div class="flex-1 min-w-0">
              <div class="text-sm text-white">
                <span class="font-medium">{{ skip.user.display_name }}</span>
                <span class="text-xs text-slate-500 ml-2">{{ formatRelativeTime(skip.skipped_at) }}</span>
              </div>
              <p v-if="skip.reason" class="text-xs text-slate-400 mt-0.5">"{{ skip.reason }}"</p>
            </div>
          </div>
        </div>
      </section>
    </template>
    <EditMovieModal
      :open="showEditModal"
      :movie="movie"
      @close="showEditModal = false"
      @updated="handleMovieUpdated"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeft,
  Check,
  Circle,
  ExternalLink,
  EyeOff,
  Film,
  Lock,
  Pencil,
  SkipForward,
  Star,
  Trash2,
} from 'lucide-vue-next'
import AvatarGroup from '@/components/AvatarGroup.vue'
import EditMovieModal from '@/components/EditMovieModal.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'
import type { MovieDetail, MovieRatingsResponse, ReviewItem, SkipItem } from '@/types'
import { formatRelativeTime, formatRuntime } from '@/utils/formatDate'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const groupsStore = useGroupsStore()
const toast = useToastStore()

const movie = ref<MovieDetail | null>(null)
const ratingsData = ref<MovieRatingsResponse | null>(null)
const reviews = ref<ReviewItem[]>([])
const skips = ref<SkipItem[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

const reviewText = ref('')
const editingReview = ref(false)
const showSkipForm = ref(false)
const skipReason = ref('')
const showEditModal = ref(false)

const movieId = computed(() => Number(route.params.movieId))
const myReview = computed(() => reviews.value.find((r) => r.is_me) || null)
const canDeleteMovie = computed(
  () => Boolean(movie.value && (groupsStore.isGroupAdmin || movie.value.added_by.id === auth.user?.id))
)

async function loadAll() {
  if (!Number.isFinite(movieId.value)) {
    error.value = 'Invalid movie ID'
    loading.value = false
    return
  }
  loading.value = true
  error.value = null
  try {
    const [mRes, rRes, rvRes, sRes] = await Promise.all([
      api.get<MovieDetail>(`/movies/${movieId.value}`),
      api.get<MovieRatingsResponse>(`/movies/${movieId.value}/ratings`),
      api.get<ReviewItem[]>(`/movies/${movieId.value}/reviews`),
      api.get<SkipItem[]>(`/movies/${movieId.value}/skips`),
    ])
    movie.value = mRes.data
    ratingsData.value = rRes.data
    reviews.value = rvRes.data
    skips.value = sRes.data
    skipReason.value = mRes.data.my_skip_reason || ''
  } catch (err) {
    error.value = extractApiError(err, 'Failed to load movie')
  } finally {
    loading.value = false
  }
}

async function handleToggleWatch() {
  if (!movie.value) return
  try {
    const { data } = await api.post(`/movies/${movie.value.id}/watch`, {})
    movie.value.my_watched = data.watched
    movie.value.watched_by = data.watched_by
    toast.success(data.watched ? 'Marked as watched' : 'Marked as not watched')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not update watch status'))
  }
}

async function submitRating(score: number) {
  if (!movie.value) return
  try {
    const { data } = await api.put<MovieRatingsResponse>(`/movies/${movie.value.id}/ratings`, {
      rating_value: score,
      mark_watched: true,
    })
    ratingsData.value = data
    const mRes = await api.get<MovieDetail>(`/movies/${movie.value.id}`)
    movie.value = mRes.data
    toast.success(`Rated ${score}/10 — all club ratings revealed!`)
  } catch (err) {
    toast.error(extractApiError(err, 'Could not submit rating'))
  }
}

async function removeRating() {
  if (!movie.value) return
  try {
    await api.delete(`/movies/${movie.value.id}/ratings`)
    const [mRes, rRes] = await Promise.all([
      api.get<MovieDetail>(`/movies/${movie.value.id}`),
      api.get<MovieRatingsResponse>(`/movies/${movie.value.id}/ratings`),
    ])
    movie.value = mRes.data
    ratingsData.value = rRes.data
    toast.info('Rating cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not clear rating'))
  }
}

function startEditReview(review: ReviewItem) {
  reviewText.value = review.review_text
  editingReview.value = true
}

function cancelEditReview() {
  reviewText.value = ''
  editingReview.value = false
}

async function submitReview() {
  if (!movie.value || !reviewText.value.trim()) return
  try {
    if (editingReview.value && myReview.value) {
      const { data } = await api.put<ReviewItem>(`/reviews/${myReview.value.id}`, {
        review_text: reviewText.value.trim(),
      })
      reviews.value = reviews.value.map((r) => (r.id === data.id ? data : r))
      toast.success('Review updated')
    } else {
      const { data } = await api.post<ReviewItem>(`/movies/${movie.value.id}/reviews`, {
        review_text: reviewText.value.trim(),
      })
      reviews.value.unshift(data)
      toast.success('Review posted')
    }
    reviewText.value = ''
    editingReview.value = false
  } catch (err) {
    toast.error(extractApiError(err, 'Could not save review'))
  }
}

async function deleteReview(reviewId: number) {
  try {
    await api.delete(`/reviews/${reviewId}`)
    reviews.value = reviews.value.filter((r) => r.id !== reviewId)
    editingReview.value = false
    toast.info('Review deleted')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not delete review'))
  }
}

async function saveSkip() {
  if (!movie.value) return
  try {
    await api.post(`/movies/${movie.value.id}/skips`, {
      reason: skipReason.value.trim() || null,
    })
    const [mRes, sRes] = await Promise.all([
      api.get<MovieDetail>(`/movies/${movie.value.id}`),
      api.get<SkipItem[]>(`/movies/${movie.value.id}/skips`),
    ])
    movie.value = mRes.data
    skips.value = sRes.data
    showSkipForm.value = false
    toast.info('Movie marked as skipped')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not skip movie'))
  }
}

async function removeSkip() {
  if (!movie.value) return
  try {
    await api.delete(`/movies/${movie.value.id}/skips`)
    const [mRes, sRes] = await Promise.all([
      api.get<MovieDetail>(`/movies/${movie.value.id}`),
      api.get<SkipItem[]>(`/movies/${movie.value.id}/skips`),
    ])
    movie.value = mRes.data
    skips.value = sRes.data
    skipReason.value = ''
    showSkipForm.value = false
    toast.info('Skip removed')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not remove skip'))
  }
}

function handleMovieUpdated(updated: MovieDetail) {
  movie.value = updated
}

async function handleDeleteMovie() {
  if (!movie.value) return
  if (!window.confirm(`Delete "${movie.value.title}" from the shared list? This removes all ratings and reviews.`)) {
    return
  }
  try {
    await api.delete(`/movies/${movie.value.id}`)
    toast.success('Movie deleted')
    router.replace('/movies')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not delete movie'))
  }
}

onMounted(loadAll)
watch(() => route.params.movieId, loadAll)
</script>
