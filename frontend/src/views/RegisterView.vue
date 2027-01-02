<template>
  <div class="min-h-screen bg-navy-950 flex items-center justify-center p-4">
    <div class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-8 shadow-2xl">
      <div class="flex flex-col items-center mb-6">
        <span class="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-500 shadow-lg shadow-brand-500/25 mb-3">
          <Clapperboard class="h-8 w-8 text-white" />
        </span>
        <h1 class="text-2xl font-bold text-white text-center">
          {{ auth.isAuthenticated && groupName ? `Join ${groupName}` : 'Movie Night' }}
        </h1>
        <p class="text-sm text-slate-400 mt-1 text-center">
          {{ auth.isAuthenticated ? 'Accept your group invitation' : 'Create your account' }}
        </p>
      </div>

      <!-- Initial URL token verification spinner -->
      <div v-if="initialChecking" class="py-10 flex justify-center">
        <div class="h-7 w-7 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
      </div>

      <!-- Validate invite token -->
      <form v-else-if="!validated" class="space-y-4" @submit.prevent="checkToken">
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
          {{ checking ? 'Checking...' : 'Continue' }}
        </button>
      </form>

      <!-- Already signed-in user: 1-click Join Group -->
      <div v-else-if="auth.isAuthenticated" class="space-y-4">
        <div class="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-sm text-emerald-200">
          You're signed in as <strong class="text-white">{{ auth.user?.display_name }}</strong>
          ({{ auth.user?.email }}). Click below to join
          <strong class="text-white">{{ groupName || 'this group' }}</strong>.
        </div>

        <div v-if="error" class="rounded-xl bg-red-500/10 border border-red-500/30 px-3.5 py-2.5 text-sm text-red-200">
          {{ error }}
        </div>

        <button
          type="button"
          :disabled="submitting"
          class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 text-sm disabled:opacity-50"
          @click="acceptAsSignedInUser"
        >
          {{ submitting ? 'Joining...' : `Join ${groupName || 'Group'}` }}
        </button>

        <div class="text-center">
          <router-link to="/movies" class="text-xs text-slate-400 hover:text-white">
            Back to Movie Night
          </router-link>
        </div>
      </div>

      <!-- New User Registration -->
      <form v-else class="space-y-4" @submit.prevent="submitRegister">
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
          class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 text-sm disabled:opacity-50"
        >
          {{ submitting ? 'Creating account...' : 'Create Account' }}
        </button>
      </form>

      <div v-if="!auth.isAuthenticated && !initialChecking" class="mt-6 text-center text-xs text-slate-400">
        Already have an account?
        <router-link :to="loginLink" class="text-brand-500 hover:underline font-medium">
          Sign in
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Clapperboard } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useNotificationsStore } from '@/stores/notifications'
import { useToastStore } from '@/stores/toast'
import type { InviteAcceptResponse, InviteValidation } from '@/types'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const groupsStore = useGroupsStore()
const notificationsStore = useNotificationsStore()
const toast = useToastStore()

const token = ref('')
const groupName = ref('')
const validated = ref(false)
const checking = ref(false)
const initialChecking = ref(false)
const submitting = ref(false)
const error = ref<string | null>(null)

const displayName = ref('')
const email = ref('')
const password = ref('')

const loginLink = computed(() => {
  const trimmed = token.value.trim()
  return trimmed ? { name: 'Login', query: { invite: trimmed } } : { name: 'Login' }
})

async function checkToken() {
  const trimmed = token.value.trim()
  if (!trimmed) return
  checking.value = true
  error.value = null
  try {
    const { data } = await api.get<InviteValidation>(`/invites/validate/${encodeURIComponent(trimmed)}`)
    if (!data.valid) {
      error.value = data.message || 'Invalid invitation token'
      return
    }
    if (!auth.isAuthenticated && data.account_exists) {
      await router.replace({ name: 'Login', query: { invite: trimmed } })
      return
    }
    groupName.value = data.group_name || ''
    displayName.value = data.display_name || ''
    email.value = data.email || ''
    validated.value = true
  } catch (err) {
    error.value = extractApiError(err, 'Could not verify invitation')
  } finally {
    checking.value = false
    initialChecking.value = false
  }
}

async function acceptAsSignedInUser() {
  submitting.value = true
  error.value = null
  try {
    const { data } = await api.post<InviteAcceptResponse>('/invites/accept', {
      token: token.value.trim(),
    })
    await groupsStore.fetchGroups(data.group.id)
    notificationsStore.fetchNotifications().catch(() => {})
    toast.success(
      data.already_member
        ? `You're already in "${data.group.name}"!`
        : `Welcome to "${data.group.name}"!`
    )
    router.replace('/movies')
  } catch (err) {
    error.value = extractApiError(err, 'Could not accept invitation')
  } finally {
    submitting.value = false
  }
}

async function submitRegister() {
  submitting.value = true
  error.value = null
  try {
    await auth.registerWithInvite({
      token: token.value.trim(),
      display_name: displayName.value.trim(),
      email: email.value.trim(),
      password: password.value,
    })
    toast.success(`Welcome to ${groupName.value || 'Movie Night'}!`)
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
    initialChecking.value = true
    void checkToken()
  }
})
</script>
