<template>
  <div class="space-y-4">
    <div class="flex justify-between items-center mb-6">
      <h1 class="text-2xl font-bold text-white">Movies to Watch</h1>
      <div class="text-gray-400">{{ movies.length }} movies in list</div>
    </div>

    <!-- Filter/Search -->
    <div class="bg-gray-800 rounded-lg p-4 flex gap-4 items-center">
      <input
        v-model="searchQuery"
        type="text"
        placeholder="Search movies..."
        class="flex-1 bg-gray-700 border-none text-white rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500"
      />
    </div>

    <!-- Movie Grid -->
    <div v-if="filteredMovies.length > 0" class="grid grid-cols-3 gap-4">
      <div
        v-for="movie in filteredMovies"
        :key="movie.id"
        class="bg-gray-800 rounded-lg overflow-hidden hover:shadow-lg transition-shadow cursor-pointer"
        @click="viewMovie(movie)"
      >
        <!-- Poster -->
        <div 
          class="aspect-[2/3] bg-gray-700 relative"
          :style="{ backgroundImage: movie.poster_path ? `url(${movie.poster_path})` : 'none', backgroundSize: 'cover' }"
        >
          <div v-if="!movie.poster_path" class="w-full h-full flex items-center justify-center text-gray-500">
            No poster
          </div>
          
          <!-- Overlay on hover -->
          <div class="absolute inset-0 bg-black/80 opacity-0 hover:opacity-100 transition-opacity flex flex-col justify-between p-4">
            <button @click.stop="markWatched(movie)" class="w-full bg-green-600 hover:bg-green-700 text-white font-semibold py-2 rounded mb-2">
              Mark as Watched (No Rating)
            </button>
            
            <div class="space-y-2">
              <button 
                :disabled="hasRating(movie)"
                @click.stop="openRateModal(movie)"
                class="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:text-gray-400 text-white font-semibold py-2 rounded"
              >
                {{ hasRating(movie) ? 'Rated' : 'Rate Movie' }}
              </button>
              
              <button 
                v-if="!hasRating(movie)"
                @click.stop="openReviewModal(movie)"
                class="w-full bg-purple-600 hover:bg-purple-700 text-white font-semibold py-2 rounded"
              >
                Add Review
              </button>
              
              <button 
                v-if="!hasSkipLog(movie)"
                @click.stop="openSkipModal(movie)"
                class="w-full bg-red-600 hover:bg-red-700 text-white font-semibold py-2 rounded"
              >
                Skip Movie
              </button>
            </div>
          </div>
        </div>

        <!-- Title -->
        <div class="p-3">
          <h3 class="font-semibold text-white truncate">{{ movie.title }}</h3>
          <p v-if="movie.tmdb_id" class="text-sm text-gray-500">#{{ movie.tmdb_id }}</p>
          
          <!-- Watched status -->
          <div 
            v-if="hasRating(movie)"
            class="mt-2 inline-flex items-center gap-1 text-xs text-green-400 bg-green-900/30 px-2 py-1 rounded"
          >
            <svg xmlns="http://www.w3.org/2000/svg" class="h-3 w-3" viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
            </svg>
            Watched by you
          </div>
          
          <!-- Rating -->
          <div 
            v-if="hasRating(movie)"
            class="mt-2 inline-flex items-center gap-1 text-xs text-white bg-blue-900/30 px-2 py-1 rounded"
          >
            <span :class="getRatingColor(movie.rating_value)">★</span>
            {{ movie.rating_value }}
          </div>
        </div>
      </div>
    </div>

    <!-- Empty state -->
    <div v-else class="text-center py-12 bg-gray-800 rounded-lg">
      <p class="text-gray-400">No movies found matching your search</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { fetchMovies } from '../services/api.js'

// Load movies from API (with mock fallback)
const movies = ref([])
const loading = ref(true)
const error = ref(null)

onMounted(async () => {
  try {
    const data = await fetchMovies()
    movies.value = Array.isArray(data) ? data : [data]
  } catch (err) {
    console.error('Failed to load movies:', err)
    // Fallback mock data
    movies.value = [
      { id: 1, title: 'Movie 1', tmdb_id: 123, poster_path: null },
      { id: 2, title: 'Movie 2', tmdb_id: 456, poster_path: null },
      { id: 3, title: 'Movie 3', tmdb_id: 789, poster_path: null },
    ]
  } finally {
    loading.value = false
  }
})

const searchQuery = ref('')

const filteredMovies = computed(() => {
  if (!searchQuery.value) return movies.value
  return movies.value.filter(m => m.title.toLowerCase().includes(searchQuery.value.toLowerCase()))
})

// Check localStorage for user's rating state
function hasRating(movie): boolean {
  const key = `rating_${movie.id}`
  return localStorage.getItem(key) !== null
}

function getRatingValue(movie): number {
  const key = `rating_${movie.id}`
  return parseInt(localStorage.getItem(key) || '0')
}

// Store rating locally (would sync with backend later)
async function updateRating(movie, score, watched) {
  try {
    // Store in localStorage for now
    localStorage.setItem(`rating_${movie.id}`, score.toString())
    if (watched) {
      localStorage.setItem(`watched_${movie.id}`, '1')
    } else {
      localStorage.removeItem(`watched_${movie.id}`)
    }
    
    // Later: call API.addRating() with auth token
    // await addRating(movie.tmdb_id, currentUser.id, score, watched)
  } catch (err) {
    console.error('Failed to store rating:', err)
  }
}

function viewMovie(movie): void {
  // Navigate to detail view (would be in routes)
  console.log('Viewing movie:', movie)
}

function markWatched(movie): void {
  console.log('Marking as watched:', movie.id)
  // Call POST /movies/{movie_id}/rating-watch
}

function openRateModal(movie): void {
  console.log('Opening rate modal for:', movie.id)
}

function openReviewModal(movie): void {
  console.log('Opening review modal for:', movie.id)
}

function openSkipModal(movie): void {
  console.log('Opening skip modal for:', movie.id)
}

function getRatingColor(value): string {
  const colors = ['text-gray-400', 'text-blue-400', 'text-green-400', 'text-yellow-400', 
                  'text-orange-400', 'text-purple-400', 'text-pink-400', 'text-red-400',
                  'text-brown-500', 'text-black']
  return colors[value - 1] || 'text-gray-400'
}

</script>
