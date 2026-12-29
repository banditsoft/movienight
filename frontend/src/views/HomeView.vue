<template>
  <div class="space-y-6">
    <h1 class="text-3xl font-bold text-white mb-4">Welcome to The Fellowship of the Reel</h1>
    
    <!-- Quick Actions -->
    <div class="grid grid-cols-2 gap-4">
      <router-link 
        to="/movies" 
        class="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors"
      >
        Browse Movies
      </router-link>
      
      <button 
        v-if="userStore.isAuthenticated"
        @click="$router.push('/activity')"
        class="bg-green-600 hover:bg-green-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors"
      >
        View Activity (New!)
      </button>
      
      <button 
        v-else
        @click="loginPrompt()"
        class="bg-purple-600 hover:bg-purple-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors"
      >
        Login to View Activity (New!)
      </button>
    </div>

    <!-- Stats -->
    <div class="grid grid-cols-3 gap-4 bg-gray-800 rounded-lg p-4">
      <div class="text-center">
        <div class="text-2xl font-bold text-white">{{ stats.totalMovies }}</div>
        <div class="text-sm text-gray-400">Movies in List</div>
      </div>
      <div class="text-center">
        <div class="text-xl font-bold text-red-400">{{ stats.unwatchedCount }}</div>
        <div class="text-xs text-gray-400">Unwatched by me</div>
      </div>
      <div class="text-center">
        <div class="text-xl font-bold text-green-400">{{ stats.watchedCount }}</div>
        <div class="text-xs text-gray-400">Watched by me</div>
      </div>
    </div>

    <!-- Features -->
    <div class="bg-gray-800 rounded-lg p-6 mt-6">
      <h2 class="text-xl font-semibold text-white mb-4">Features</h2>
      <ul class="space-y-2 text-gray-300">
        <li class="flex items-center gap-2">
          <span class="text-green-400">✓</span> View and rate movies on the shared list
        </li>
        <li class="flex items-center gap-2">
          <span class="text-green-400">✓</span> Add reviews with 140 character limit
        </li>
        <li class="flex items-center gap-2">
          <span class="text-green-400">✓</span> Track watched status for movies
        </li>
        <li class="flex items-center gap-2" v-if="userStore.isAuthenticated">
          <span class="text-blue-400">➕</span> View other members' activity and ratings
        </li>
        <li class="flex items-center gap-2" v-else>
          <span class="text-blue-400">➕</span> Login to access member activity features
        </li>
        <li class="flex items-center gap-2">
          <span class="text-yellow-400">!</span> Skip movies with reasons (shared list feature)
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useUserStore } from '../stores/user'

const userStore = useUserStore()

const stats = ref({
  totalMovies: 0,
  unwatchedCount: 0,
  watchedCount: 0,
})

// In production, this would fetch real stats
function loadStats(): void {
  // Would call backend /movies endpoint here
  stats.value = {
    totalMovies: 123,
    unwatchedCount: 98,
    watchedCount: 25,
  }
}

function loginPrompt(): void {
  alert('Login functionality would be implemented with authentication headers in production')
}

loadStats()
</script>
