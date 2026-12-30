<template>
  <div class="min-h-screen bg-navy-950 flex items-center justify-center p-4">
    <div class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-8 shadow-2xl">
      <div class="flex flex-col items-center mb-7">
        <span class="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-500 shadow-lg shadow-brand-500/25 mb-3">
          <Clapperboard class="h-8 w-8 text-white" />
        </span>
        <h1 class="text-2xl font-bold text-white">Movie Night</h1>
        <p class="text-sm text-slate-400 mt-1">Sign in to the shared movie list</p>
      </div>

      <form class="space-y-4" @submit.prevent="submit">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
          <input
            v-model="email"
            required
            autocomplete="email"
            type="email"
            placeholder="you@example.com"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
          <input
            v-model="password"
            required
            autocomplete="current-password"
            type="password"
            placeholder="••••••••"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div v-if="error" class="rounded-xl bg-red-500/10 border border-red-500/30 px-3.5 py-2.5 text-sm text-red-200">
          {{ error }}
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 text-sm transition-colors disabled:opacity-50"
        >
          {{ loading ? 'Signing in...' : 'Sign In' }}
        </button>
      </form>

      <div class="mt-6 text-center text-xs text-slate-400">
        Have an invitation link or code?
        <router-link to="/register" class="text-brand-500 hover:underline font-medium">
          Register with invite
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Clapperboard } from 'lucide-vue-next'
import { extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref<string | null>(null)

async function submit() {
  loading.value = true
  error.value = null
  try {
    await auth.login(email.value.trim(), password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/movies'
    router.replace(redirect)
  } catch (err) {
    error.value = extractApiError(err, 'Invalid credentials')
  } finally {
    loading.value = false
  }
}
</script>
