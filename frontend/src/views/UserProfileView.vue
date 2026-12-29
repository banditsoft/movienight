<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="bg-gray-800 rounded-lg p-6">
      <button @click="$router.back()" class="text-sm text-gray-400 hover:text-white transition-colors mb-2">
        ← Back to Activity
      </button>

      <!-- Loading state -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-12">
        <svg class="animate-spin h-10 w-10 text-blue-400 mb-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        <p class="text-gray-400">Loading profile...</p>
      </div>

      <!-- User Info -->
      <div v-else-if="user" class="space-y-4">
        <!-- User Info -->
        <div class="flex items-center gap-6">
          <div class="w-24 h-24 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center text-white text-3xl font-bold">
            {{ getInitials(user.display_name || user.email) }}
          </div>
          
          <div class="flex-1 space-y-2">
            <div class="flex justify-between items-start">
              <h1 class="text-2xl font-bold text-white">{{ user.display_name || 'User ' + user.id }}</h1>
              <span v-if="user.email" class="text-sm text-gray-400 bg-gray-700 px-3 py-1 rounded-full">
                {{ user.email }}
              </span>
            </div>
            
            <div v-if="user.created_at" class="flex items-center gap-2 text-sm text-gray-400">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              Joined {{ formatDate(user.created_at) }}
            </div>
          </div>
        </div>

        <!-- Stats grid - use merged activity fields -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4 border-t border-gray-700">
          <div class="text-center">
            <div class="text-3xl font-bold text-blue-400">{{ user.movie_ratings_count || user.movie_ratings?.length || 0 }}</div>
            <div class="text-sm text-gray-400">Movies Rated</div>
          </div>
          
          <div class="text-center">
            <div class="text-3xl font-bold text-yellow-400">{{ user.total_reviews_written || user.reviews_written || 0 }}</div>
            <div class="text-sm text-gray-400">Reviews Written</div>
          </div>
          
          <div class="text-center">
            <div class="text-3xl font-bold text-red-400">{{ user.total_skips || user.skips_count || 0 }}</div>
            <div class="text-sm text-gray-400">Movies Skipped</div>
          </div>
          
          <div class="text-center">
            <div class="text-3xl font-bold text-green-400">{{ user.watched_count || user.movies_watched?.length || 0 }}</div>
            <div class="text-sm text-gray-400">Movies Watched</div>
          </div>
        </div>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="text-center py-12 bg-gray-800 rounded-lg">
        <p class="text-red-400">{{ error }}</p>
        <button @click="$router.back()" class="mt-4 text-blue-400 hover:text-blue-300">
          ← Back to Activity
        </button>
      </div>

    </div>

    <!-- User's Watched Movies -->
    <div v-if="user?.movie_ratings && user.movie_ratings.length > 0" class="bg-gray-800 rounded-lg p-6">
      <h2 class="text-xl font-semibold text-white mb-4">Watched Movies</h2>
      
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div v-for="movie in user.movie_ratings.slice(0, 8)" :key="movie.id" class="aspect-[2/3] rounded-lg overflow-hidden bg-gray-700 relative hover:opacity-90 transition-opacity cursor-pointer" @click="navigateToMovie(movie.tmdb_id)">
          <img 
            v-if="movie.poster_path"
            :src="movie.poster_path" 
            :alt="movie.title || 'Unknown'"
            class="w-full h-full object-cover"
          />
          <div v-else class="w-full h-full flex items-center justify-center text-gray-500 text-sm">
            No poster
          </div>
          
          <!-- Overlay -->
          <div class="absolute inset-0 bg-gradient-to-t from-black/90 via-transparent to-transparent flex flex-col justify-end p-3">
            <p class="text-white text-xs truncate">{{ movie.title || 'Unknown' }}</p>
            <p :class="getRatingColor(movie.rating_value)" class="text-sm font-bold">{{ movie.rating_value }} ★</p>
          </div>
        </div>
      </div>

      <!-- View all button -->
      <button @click="viewAllMovies" class="mt-4 text-blue-400 hover:text-blue-300 text-sm">
        View all {{ user.movie_ratings.length }} movies →
      </button>
    </div>

    <!-- Reviews Section -->
    <div v-if="user?.reviews_written > 0 && reviews" class="bg-gray-800 rounded-lg p-6">
      <h2 class="text-xl font-semibold text-white mb-4">Reviews</h2>
      
      <div v-if="reviews.length > 0" class="space-y-4 max-h-96 overflow-y-auto pr-2">
        <div v-for="review in reviews" :key="review.id" class="bg-gray-750 rounded-lg p-4 hover:bg-gray-700 transition-colors">
          <div class="flex justify-between items-start mb-2">
            <span class="text-gray-300 text-sm">{{ review.title || 'Unknown' }}</span>
            <span :class="getRatingColor(review.rating_value)" class="text-sm font-bold">{{ review.rating_value }} ★</span>
          </div>
          <p v-if="review.comment" class="text-gray-400 text-sm italic">"'{{ review.comment }}'"</p>
          <p v-else class="text-gray-500 text-xs">No comments provided</p>
          <span class="text-xs text-gray-600">Added {{ formatDate(review.created_at) }}</span>
        </div>
      </div>

      <div v-else class="text-center py-4 text-gray-500 text-sm">
        No reviews written yet
      </div>
    </div>

    <!-- Skips Logs Section -->
    <div v-if="skips.length > 0" class="bg-gray-800 rounded-lg p-6">
      <h2 class="text-xl font-semibold text-white mb-4">Skipped Movies</h2>
      
      <div v-if="skips.length > 0" class="space-y-3 max-h-96 overflow-y-auto pr-2">
        <div v-for="skip in skips" :key="skip.id" class="bg-gray-750 rounded-lg p-4 hover:bg-gray-700 transition-colors">
          <div class="flex items-center gap-3">
            <img 
              v-if="skip.movie?.poster_path"
              :src="skip.movie.poster_path" 
              :alt="skip.movie.title || 'Unknown'"
              class="w-16 h-24 object-cover rounded bg-gray-700"
            />
            <div v-else class="w-16 h-24 bg-gray-700 rounded flex items-center justify-center">
              <span class="text-gray-500 text-xs">No poster</span>
            </div>
            
            <div class="flex-1 min-w-0">
              <p class="text-white text-sm font-medium truncate">{{ skip.movie?.title || 'Unknown Movie' }}</p>
              <p v-if="skip.reason" class="text-gray-400 text-xs mt-1">{{ skip.reason }}</p>
              <span class="text-xs text-gray-600">Skipped {{ formatDate(skip.created_at) }}</span>
            </div>
            
            <span :class="getRatingColor(skip.rating_value || 0)" class="text-xs font-bold">
              {{ skip.rating_value }} ★
            </span>
          </div>
        </div>
      </div>

      <div v-else class="text-center py-4 text-gray-500 text-sm">
        No movies skipped yet
      </div>
    </div>

    <!-- Empty state (only shown if user is null and no errors) -->
    <div v-if="!user && !error" class="text-center py-12 bg-gray-800 rounded-lg">
      <p class="text-gray-400">Loading profile...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../services/api.js'

const route = useRoute()
const router = useRouter()

// State
const user = ref(null)
const reviews = ref([])
const skips = ref([])
const loading = ref(true)
const error = ref(null)

function getInitials(name): string {
  if (!name) return '?'
  return name
    .trim()
    .split(' ')
    .map(n => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
}

function formatDate(dateString): string {
  if (!dateString) return 'Unknown'
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

function getRatingColor(value): string {
  const colors = ['text-gray-400', 'text-blue-400', 'text-green-400', 'text-yellow-400', 
                  'text-orange-400', 'text-purple-400', 'text-pink-400', 'text-red-400',
                  'text-brown-500', 'text-black']
  return colors[value - 1] || 'text-gray-400'
}

async function loadProfile(): Promise<void> {
  loading.value = true
  error.value = null
  
  const userId = route.params?.userId
  if (!userId) return

  try {
    // Fetch user's basic info and profile
    const response = await api.get(`/users/${userId}`)
    user.value = { ...response.data }
    
    // Merge activity data fields into user object
    const activityData = await api.get(`/users/${userId}/activity`)
    user.value = { ...user.value, ...activityData.data }
    
    // Fetch reviews for this user
    const reviewsResponse = await api.get(`/users/${userId}/reviews`)
    reviews.value = reviewsResponse.data || []
    
    // Fetch skip logs for this user
    const skipsResponse = await api.get(`/users/${userId}/skips`)
    skips.value = skipsResponse.data || []
  } catch (err) {
    console.error('Error loading profile:', err)
    error.value = 'Failed to load user profile'
    user.value = null
  } finally {
    loading.value = false
  }
}

function navigateToMovie(tmdbId): void {
  router.push(`/movies/${tmdbId}`)
}

function viewAllMovies(): void {
  if (user.value?.movie_ratings) {
    // Navigate to all movies or create a filtered list
    console.log('Viewing all movies for user:', user.value.id)
  }
}

onMounted(() => {
  loadProfile()
})

defineExpose({
  load,
  user,
})

</script>
