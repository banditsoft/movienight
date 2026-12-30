<template>
  <div class="min-h-screen bg-navy-950 flex items-center justify-center p-4">
    <div class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-8 shadow-2xl">
      <div class="flex flex-col items-center mb-6">
        <span class="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-500 shadow-lg shadow-brand-500/25 mb-3">
          <Clapperboard class="h-8 w-8 text-white" />
        </span>
        <h1 class="text-2xl font-bold text-white">Join Movie Night</h1>
        <p class="text-sm text-slate-400 mt-1">Invite-only member registration</p>
      </div>

      <!-- Validate invite token -->
      <form v-if="!validated" class="space-y-4" @submit.prevent="checkToken">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Invitation Token</label>
          <input
            v-model="token"
            required
            type="text"
            placeholder="Paste your invite token"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div v-if="error" class="rounded-xl bg-red-500/10 border border-red-500/30 px-3.5 py-2.5 text-sm text-red-200">
          {{ error }}
        </div>
        <button
          type="submit"
          :disabled="checking"
          class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 text-sm disabled:opacity-50"
        >
          {{ checking ? 'Checking...' : 'Verify Invitation' }}
        </button>
      </form>

      <!-- Complete registration -->
      <form v-else class="space-y-4" @submit.prevent="submit">
        <div class="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-3.5 py-2.5 text-xs text-emerald-200">
          Invitation verified<template v-if="inviteLabel"> for <strong class="text-white">{{ inviteLabel }}</strong></template>. You can adjust your details below before creating your account.
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Display Name</label>
          <input
            v-model="displayName"
            required
            type="text"
            placeholder="Alex"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Email Address</label>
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
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Password (min 8 chars)</label>
          <input
            v-model="password"
            required
            minlength="8"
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
          class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 text-sm disabled:opacity-50"
        >
          {{ submitting ? 'Creating account...' : 'Create Account' }}
        </button>
      </form>

      <div class="mt-6 text-center text-xs text-slate-400">
        Already a member?
        <router-link to="/login" class="text-brand-500 hover:underline font-medium">
          Sign in
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Clapperboard } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { InviteValidation } from '@/types'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const token = ref('')
const inviteLabel = ref('')
const validated = ref(false)
const checking = ref(false)
const submitting = ref(false)
const error = ref<string | null>(null)

const displayName = ref('')
const email = ref('')
const password = ref('')

async function checkToken() {
  if (!token.value.trim()) return
  checking.value = true
  error.value = null
  try {
    const { data } = await api.get<InviteValidation>(`/invites/validate/${encodeURIComponent(token.value.trim())}`)
    if (!data.valid) {
      error.value = data.message || 'Invalid invitation token'
      return
    }
    inviteLabel.value = data.display_name || data.email || ''
    displayName.value = data.display_name || ''
    email.value = data.email || ''
    validated.value = true
  } catch (err) {
    error.value = extractApiError(err, 'Could not verify invitation')
  } finally {
    checking.value = false
  }
}

async function submit() {
  submitting.value = true
  error.value = null
  try {
    await auth.registerWithInvite({
      token: token.value.trim(),
      display_name: displayName.value.trim(),
      email: email.value.trim(),
      password: password.value,
    })
    toast.success('Welcome to Movie Night!')
    router.replace('/movies')
  } catch (err) {
    error.value = extractApiError(err, 'Registration failed')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  if (typeof route.query.token === 'string' && route.query.token.trim()) {
    token.value = route.query.token.trim()
    checkToken()
  }
})
</script>
