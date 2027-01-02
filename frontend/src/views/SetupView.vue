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
          <label class="block text-xs font-medium text-slate-300 mb-1.5">First Movie Group Name (optional)</label>
          <input
            v-model="groupName"
            maxlength="100"
            type="text"
            placeholder="e.g. Movie Night, Friends, or Family"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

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

      <div class="mt-6 pt-5 border-t border-navy-800 space-y-3">
        <div class="text-center">
          <h2 class="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Restoring from a backup?
          </h2>
          <p class="text-xs text-slate-500 mt-1">
            Upload a Movie Night JSON backup to restore your accounts and data instead of creating a new admin.
          </p>
        </div>

        <label
          class="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-navy-850 hover:bg-navy-800 border border-navy-700 text-slate-200 font-semibold py-2.5 text-sm transition-colors cursor-pointer"
          :class="{ 'opacity-50 pointer-events-none': submitting || restoring }"
        >
          <Upload class="h-4 w-4" />
          <span>{{ restoring ? 'Restoring backup...' : 'Restore from Backup (.json)' }}</span>
          <input
            ref="restoreInput"
            type="file"
            accept=".json,application/json"
            class="sr-only"
            :disabled="submitting || restoring"
            @change="handleRestore"
          />
        </label>
      </div>

      <p class="mt-6 text-center text-xs text-slate-500">
        This setup page locks permanently as soon as the first account is created or a backup is restored.
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Clapperboard, Upload } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const auth = useAuthStore()
const router = useRouter()
const toast = useToastStore()

const groupName = ref('')
const displayName = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const submitting = ref(false)
const restoring = ref(false)
const restoreInput = ref<HTMLInputElement | null>(null)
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
      group_name: groupName.value.trim() || undefined,
    })
    toast.success('Admin account created! Invite friends from Members.')
    router.replace('/movies')
  } catch (err) {
    error.value = extractApiError(err, 'Setup failed')
  } finally {
    submitting.value = false
  }
}

async function handleRestore(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  error.value = null
  restoring.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await api.post<{ total_rows: number }>('/auth/setup/restore', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    auth.hasUsers = true
    toast.success(`Backup restored (${data.total_rows} records). Please sign in.`)
    router.replace('/login')
  } catch (err) {
    error.value = extractApiError(err, 'Backup restore failed')
  } finally {
    restoring.value = false
    if (restoreInput.value) restoreInput.value.value = ''
  }
}
</script>
