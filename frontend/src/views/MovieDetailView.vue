<template>
  <div class="space-y-6">
    <!-- Back button -->
    <button @click="$router.back()" class="text-sm text-gray-400 hover:text-white transition-colors mb-2">
      ← Back to Movies
    </button>

    <!-- Movie Header -->
    <div class="bg-gray-800 rounded-lg p-6">
      <div v-if="movie" class="space-y-4">
        <!-- Poster -->
        <div class="aspect-[2/3] rounded-lg overflow-hidden bg-gray-700 relative">
          <img 
            v-if="movie.poster_path"
            :src="movie.poster_path" 
            :alt="movie.title"
            class="w-full h-full object-cover hover:opacity-90 transition-opacity cursor-pointer"
            @click="openOnIMDB()"
          />
          <div v-else class="w-full h-full flex items-center justify-center text-gray-500">
            No poster available
          </div>
          
          <!-- Hover overlay -->
          <div class="absolute inset-0 bg-black/80 opacity-0 hover:opacity-100 transition-opacity flex flex-col justify-between p-4">
            <button @click.stop="openOnIMDB()" class="text-white text-sm hover:text-green-400">
              View on IMDb
            </button>
          </div>
        </div>

        <!-- Info -->
        <div class="space-y-3">
          <h1 class="text-2xl font-bold text-white">{{ movie?.title }}</h1>
          <div v-if="movie?.tmdb_id" class="flex gap-4 text-sm text-gray-400">
            <span class="bg-gray-700 px-2 py-1 rounded">#{{ movie.tmdb_id }}</span>
          </div>
          
          <!-- Watched status -->
          <div v-if="hasRating" class="flex items-center gap-2 text-green-400 bg-green-900/30 px-3 py-2 rounded">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
            </svg>
            Watched by you on {{ formatDate(watched_at) }}
          </div>

          <!-- Rating -->
          <div v-if="hasRating" class="flex items-center gap-2 text-blue-400 bg-blue-900/30 px-3 py-2 rounded">
            Your rating: 
            <span :class="getRatingColor(rating_value)">{{ rating_value }} ★</span>
          </div>

          <!-- Rating form -->
          <div v-if="canRate" class="flex items-center gap-4 mt-2 pt-4 border-t border-gray-700">
            <label class="text-sm text-gray-300">Rate this movie:</label>
            <select 
              v-model="selectedRating"
              @change="submitRating()"
              class="bg-gray-700 text-white border-none rounded px-3 py-2 focus:ring-2 focus:ring-blue-500"
            >
              <option :value="null">Add a rating</option>
              <option v-for="i in 10" :key="i" :value="i">{{ i }} ★</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Empty state -->
      <div v-else class="text-center py-12 bg-gray-800 rounded-lg">
        <p class="text-gray-400">Movie not found</p>
        <button @click="$router.back()" class="mt-4 text-blue-400 hover:text-blue-300">
          ← Back to Movies
        </button>
      </div>
    </div>

    <!-- Reviews and Ratings Section -->
    <div v-if="movie" class="space-y-4">
      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-semibold text-white mb-4">Reviews & Ratings</h2>
        
        <!-- Reviews List -->
        <div v-if="reviews && reviews.length > 0" class="space-y-4">
          <div v-for="review in reviews" :key="review.id" class="bg-gray-750 rounded-lg p-4 hover:bg-gray-700 transition-colors">
            <!-- Review header -->
            <div class="flex justify-between items-start mb-2">
              <div class="flex items-center gap-3">
                <div class="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center font-bold text-white">
                  {{ review.user_id ? getInitials(review.user_id) : '?' }}
                </div>
                <div>
                  <span class="text-gray-400 text-sm">User {{ review.user_id }}</span>
                </div>
              </div>
              <button 
                v-if="userStore.isAuthenticated && canDeleteReview(review)"
                @click="deleteReview(review.id)"
                class="text-xs text-red-400 hover:text-red-300"
              >
                Delete
              </button>
            </div>

            <!-- Rating -->
            <div v-if="review.rating_value" class="mb-2">
              <span class="text-blue-400">{{ review.rating_value }} ★</span>
            </div>

            <!-- Review text -->
            <p class="text-gray-300 text-sm whitespace-pre-wrap">{{ review.comment || 'No comments provided.' }}</p>
            
            <!-- Timestamp -->
            <p class="text-xs text-gray-500 mt-2">Added {{ formatDate(review.updated_at) }}</p>
          </div>
        </div>

        <!-- No reviews -->
        <div v-else class="text-center py-8 bg-gray-750 rounded-lg">
          <p class="text-gray-400 text-sm">No reviews yet</p>
        </div>

        <!-- Add Review Form -->
        <div v-if="canAddReview" class="mt-6 pt-6 border-t border-gray-700">
          <h3 class="text-lg font-semibold text-white mb-3">Add a Review</h3>
          <div class="space-y-3">
            <select 
              v-model="selectedRatingForReview"
              @change="submitReview()"
              class="w-full bg-gray-700 text-white border-none rounded px-4 py-2 focus:ring-2 focus:ring-blue-500"
            >
              <option :value="null">Add a rating (optional)</option>
              <option v-for="i in 10" :key="i" :value="i">{{ i }} ★</option>
            </select>
            
            <textarea 
              v-model="reviewText"
              rows="4"
              maxlength="140"
              placeholder="Share your thoughts about this movie..."
              class="w-full bg-gray-700 text-white border-none rounded px-4 py-2 focus:ring-2 focus:ring-blue-500 resize-none"
            ></textarea>
            
            <div class="flex justify-between items-center">
              <span class="text-xs text-gray-500">{{ reviewText.length }}/140 characters</span>
              <button 
                @click="submitReview()"
                class="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-6 rounded"
              >
                Submit Review
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty state if no movie -->
    <div v-if="!movie" class="text-center py-12 bg-gray-800 rounded-lg">
      <p class="text-gray-400">Loading movie details...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useUserStore } from '../stores/user'
import { getMovie, getRating, addRating, deleteReview } from '../services/api.js'

const userStore = useUserStore()

// API state
const movie = ref(null)
const error = ref(null)
const loading = ref(true)
const reviews = ref([])
const skipLog = ref(null) // For skip log data

// Local rating/watched state (synced with backend later)
const hasRating = ref(false)
const rating_value = ref(0)
const watched_at = ref(null)

// Form state
const selectedRating = ref(null)
const reviewText = ref('')
const selectedRatingForReview = ref(null)

onMounted(async () => {
  if (!userStore.user_id) return // Don't load if not authenticated
  
  try {
    const [movieData, ratingData] = await Promise.all([
      getMovie(movie.value?.tmdb_id || ''),
      getRating(movie.value?.tmdb_id || '')
    ])
    
    movie.value = movieData
    hasRating.value = !!ratingData
    rating_value.value = ratingData?.rating_score || 0
    watched_at.value = ratingData?.watched_at
    
    // Load reviews and skip log if they exist
    try {
      const [reviewsRes, skipRes] = await Promise.all([
        getMovie(movie.value.tmdb_id || ''), // Reuse movie response for reviews
        getSkipLog(movie.value.tmdb_id || '')
      ])
      
      reviews.value = Array.isArray(reviewsRes.reviews) ? reviewsRes.reviews : []
      skipLog.value = skipRes
      
    } catch (err) {
      console.error('Failed to load reviews/skip log:', err)
    }
    
  } catch (err) {
    console.error('Failed to load movie:', err)
    error.value = 'Failed to load movie details'
  } finally {
    loading.value = false
  }
})

// Functions
function getInitials(userId): string {
  return userId.toString().charAt(0).toUpperCase() || '?'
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

function openOnIMDB(): void {
  if (movie.value?.tmdb_id) {
    window.open(`https://www.imdb.com/title/${movie.value.tmdb_id}/`, '_blank')
  }
}

async function submitRating(): void {
  if (!selectedRating.value || !movie.value.tmdb_id) return
  
  try {
    await addRating(movie.value.tmdb_id, selectedRating.value, watched_at.value ? new Date().toISOString() : null)
    
    // Update local state
    hasRating.value = true
    rating_value.value = selectedRating.value
    
    // Clear form
    selectedRating.value = null
    
  } catch (err) {
    console.error('Failed to submit rating:', err)
    alert('Failed to submit rating. Please try again.')
  }
}

async function submitReview(): void {
  if (!reviewText.value.trim()) return
  
  // Save locally first, then sync with backend later
  const newReview = {
    id: Date.now(),
    user_id: userStore.user_id,
    rating_value: selectedRatingForReview.value || null,
    comment: reviewText.value,
    updated_at: new Date().toISOString(),
  }
  
  reviews.value.push(newReview)
  reviewText.value = ''
  selectedRatingForReview.value = null
  
  // Later: call API.addReview() with auth token when ready
}

async function deleteReview(reviewId): void {
  try {
    await deleteReview(reviewId)
    // Remove from local list
    reviews.value = reviews.value.filter(r => r.id !== reviewId)
  } catch (err) {
    console.error('Failed to delete review:', err)
    alert('Failed to delete review')
  }
}

function canDeleteReview(review): boolean {
  return userStore.user_id === review.user_id
}

function canAddReview(): boolean {
  // Check if already reviewed (would also check backend state later)
  return !hasRating.value || true
}

// Display skip log if exists
if (skipLog.value && skipLog.value.skipped_at) {
  const now = new Date().toISOString()
  const skipped = new Date(skipLog.value.skipped_at) < new Date(now)
  console.log('Skip status:', skipped ? 'expired' : 'active')
}

</script>
