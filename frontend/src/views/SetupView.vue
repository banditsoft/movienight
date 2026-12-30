<template>
  <div class="min-h-screen bg-navy-950 flex items-center justify-center p-4">
    <div class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-8 shadow-2xl">
      <div class="flex flex-col items-center mb-7">
        <span class="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-500 shadow-lg shadow-brand-500/25 mb-3">
          <Clapperboard class="h-8 w-8 text-white" />
        </span>
        <h1 class="text-2xl font-bold text-white">Welcome to Movie Night</h1>
        <p class="text-sm text-slate-400 mt-1 text-center">
          Create the first admin account to get started
        </p>
      </div>

      <form class="space-y-4" @submit.prevent="submit">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Display Name</label>
          <input
            v-model="displayName"
            required
            type="text"
            placeholder="Director"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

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
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Password (min 8 characters)</label>
          <input
            v-model="password"
            required
            minlength="8"
            autocomplete="new-password"
            type="password"
            placeholder="••••••••"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Confirm Password</label>
          <input
            v-model="confirmPassword"
            required
            minlength="8"
            autocomplete="new-password"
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
          :disabled="submitting"
          class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 text-sm transition-colors disabled:opacity-50"
        >
          {{ submitting ? 'Setting up...' : 'Create Admin Account' }}
        </button>
      </form>

      <p class="mt-6 text-center text-xs text-slate-500">
        This setup page locks permanently as soon as the first account is created.
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Clapperboard } from 'lucide-vue-next'
import { extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const auth = useAuthStore()
const router = useRouter()
const toast = useToastStore()

const displayName = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const submitting = ref(false)
const error = ref<string | null>(null)

async function submit() {
  error.value = null
  if (password.value !== confirmPassword.value) {
    error.value = 'Passwords do not match'
    return
  }

  submitting.value = true
  try {
    await auth.completeSetup({
      email: email.value.trim(),
      display_name: displayName.value.trim(),
      password: password.value,
    })
    toast.success('Admin account created! Invite friends from Members.')
    router.replace('/movies')
  } catch (err) {
    error.value = extractApiError(err, 'Setup failed')
  } finally {
    submitting.value = false
  }
}
</script>
