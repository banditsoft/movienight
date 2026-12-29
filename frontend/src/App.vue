<template>
  <div class="min-h-screen bg-gray-950 text-white">
    <nav class="border-b border-gray-800 bg-gray-900/50 backdrop-blur sticky top-0 z-50">
      <div class="max-w-6xl mx-auto px-4 py-3 flex justify-between items-center">
        <router-link to="/" class="text-xl font-bold hover:text-green-400 transition-colors">
          The Fellowship of the Reel
        </router-link>
        <div class="flex gap-4 items-center">
          <router-link to="/movies" class="text-sm text-gray-300 hover:text-white transition-colors">Movies</router-link>
          <span class="text-green-400 text-sm cursor-pointer hover:underline" @click="openSharedList()">Shared list</span>
          <button v-if="userStore.isAuthenticated" @click="logout()" class="text-sm text-red-400 hover:text-red-300">Logout</button>
        </div>
      </div>
    </nav>

    <main class="max-w-6xl mx-auto p-4">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useUserStore } from './stores/user'

const router = useRouter()
const userStore = useUserStore()

const logout = () => {
  userStore.logout()
  // Redirect to home after logout
  router.push('/')
}

const openSharedList = () => {
  // In production, this would navigate to activity overview
  router.push('/activity')
}
</script>

<style>
body {
  @apply bg-gray-950 text-white font-sans;
}
</style>
