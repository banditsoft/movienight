<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="bg-gray-800 rounded-lg p-6">
      <h1 class="text-2xl font-bold text-white mb-4">Activity Overview</h1>
      
      <!-- User selector -->
      <div class="flex items-center gap-4 mb-4">
        <label class="text-sm text-gray-300">View activity for:</label>
        <select v-model="selectedUserId" class="bg-gray-700 text-white border-none rounded px-4 py-2">
          <option :value="null">All members</option>
          <option v-for="user in users" :key="user.id" :value="user.id">
            {{ user.display_name || 'User ' + user.id }}
          </option>
        </select>
      </div>

      <!-- Stats grid -->
      <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div v-if="selectedUserId === null" class="bg-green-900/20 rounded-lg p-4 border border-green-800">
          <div class="text-sm text-gray-300 mb-1">Total Members</div>
          <div class="text-3xl font-bold text-green-400">{{ stats.totalUsers }}</div>
        </div>
        
        <div v-if="selectedUserId !== null" class="bg-blue-900/20 rounded-lg p-4 border border-blue-800">
          <div class="text-sm text-gray-300 mb-1">Movies Watched</div>
          <div class="text-3xl font-bold text-blue-400">{{ userStats?.moviesWatched || 0 }}</div>
        </div>

        <div v-if="selectedUserId !== null" class="bg-yellow-900/20 rounded-lg p-4 border border-yellow-800">
          <div class="text-sm text-gray-300 mb-1">Reviews Written</div>
          <div class="text-3xl font-bold text-yellow-400">{{ userStats?.reviewsWritten || 0 }}</div>
        </div>

        <div v-if="selectedUserId !== null" class="bg-red-900/20 rounded-lg p-4 border border-red-800">
          <div class="text-sm text-gray-300 mb-1">Movies Skipped</div>
          <div class="text-3xl font-bold text-red-400">{{ userStats?.moviesSkipped || 0 }}</div>
        </div>
      </div>

      <!-- Activity timeline -->
      <div v-if="selectedUserId !== null && userStats" class="mt-6">
        <h2 class="text-lg font-semibold text-white mb-3">Recent Activity</h2>
        <div class="space-y-2 max-h-96 overflow-y-auto pr-2">
          <!-- Watched events -->
          <template v-if="userStats.watched && userStats.watched.length > 0">
            <div v-for="event in userStats.watched.slice(-10)" :key="event.id" class="bg-gray-750 rounded-lg p-3 hover:bg-gray-700">
              <div class="flex justify-between items-center">
                <span class="text-gray-300 text-sm">Watched "{{ event.title }}"</span>
                <span class="text-xs text-green-400">{{ formatDate(event.watched_at) }}</span>
              </div>
            </div>
          </template>

          <!-- Rating events -->
          <template v-if="userStats.ratings && userStats.ratings.length > 0">
            <div v-for="event in userStats.ratings.slice(-10)" :key="event.id" class="bg-gray-750 rounded-lg p-3 hover:bg-gray-700">
              <div class="flex justify-between items-center">
                <span class="text-gray-300 text-sm">Rated "{{ event.title }}"</span>
                <span class="text-xs text-blue-400">{{ formatDate(event.updated_at) }}</span>
              </div>
            </div>
          </template>

          <!-- Review events -->
          <template v-if="userStats.reviews && userStats.reviews.length > 0">
            <div v-for="event in userStats.reviews.slice(-10)" :key="event.id" class="bg-gray-750 rounded-lg p-3 hover:bg-gray-700">
              <div class="flex justify-between items-center">
                <span class="text-gray-300 text-sm">Reviewed "{{ event.title }}"</span>
                <span class="text-xs text-yellow-400">{{ formatDate(event.updated_at) }}</span>
              </div>
            </div>
          </template>

          <!-- Skip events -->
          <template v-if="userStats.skips && userStats.skips.length > 0">
            <div v-for="event in userStats.skips.slice(-10)" :key="event.id" class="bg-gray-750 rounded-lg p-3 hover:bg-gray-700">
              <div class="flex justify-between items-center">
                <span class="text-gray-300 text-sm">Skipped "{{ event.title }}"</span>
                <span class="text-xs text-red-400">{{ formatDate(event.skipped_at) }}</span>
              </div>
            </div>
          </template>

          <!-- Empty state -->
          <div v-if="[userStats.watched, userStats.ratings, userStats.reviews, userStats.skips].every(arr => arr.length === 0)" class="text-center py-4 text-gray-500">
            No activity yet
          </div>
        </div>
      </div>
    </div>

    <!-- User selector when viewing all -->
    <div v-if="selectedUserId === null" class="bg-gray-800 rounded-lg p-6">
      <h2 class="text-lg font-semibold text-white mb-3">Member Activity Summary</h2>
      <div class="space-y-3 max-h-96 overflow-y-auto pr-2">
        <template v-for="user in users" :key="user.id">
          <div class="bg-gray-750 rounded-lg p-4 hover:bg-gray-700 transition-colors">
            <div class="flex justify-between items-center mb-2">
              <span class="font-medium text-white">{{ user.display_name || 'User ' + user.id }}</span>
              <span class="text-xs text-gray-400">{{ formatDate(user.created_at) }}</span>
            </div>
            <div class="grid grid-cols-2 gap-2 text-sm">
              <div class="text-gray-300">Movies watched: {{ user.movie_ratings.length || 0 }}</div>
              <div class="text-gray-300">Reviews written: {{ user.reviews_written || 0 }}</div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Empty state -->
    <div v-if="!users && !stats" class="text-center py-12 bg-gray-800 rounded-lg">
      <p class="text-gray-400">Loading activity data...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getUsers, getUserActivity } from '../services/api.js'

// State
const selectedUserId = ref(null)
const users = ref([])
const stats = ref(null)
const userStats = ref(null)
const loading = ref(true)
const error = ref(null)

// Format date helper
function formatDate(dateString): string {
  if (!dateString) return 'Unknown'
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

// Fetch all data
async function loadData(): Promise<void> {
  loading.value = true
  error.value = null
  
  try {
    // Get all users
    users.value = await getUsers()
    
    // For the selected user, fetch detailed stats
    if (selectedUserId.value !== null) {
      const activityData = await getUserActivity(selectedUserId.value)
      userStats.value = activityData
      
      // Update user object with activity summary for display
      const user = users.value.find(u => u.id === parseInt(selectedUserId.value))
      if (user) {
        user.movie_ratings_count = activityData.total_ratings
        user.reviews_written = activityData.total_reviews
        user.movies_skipped = activityData.total_skips
        user.watched_count = activityData.total_watched
      }
    } else {
      // For all users view, fetch summary stats
      const statsData = await getUserActivity(null)
      stats.value = statsData
    }
  } catch (err) {
    console.error('Error loading activity:', err)
    error.value = 'Failed to load activity data'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
})

// Expose for parent if needed
defineExpose({
  load,
  selectedUserId,
})

</script>
