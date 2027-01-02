<template>
  <div class="space-y-6">
    <!-- Profile -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5">
      <div>
        <h2 class="text-lg font-bold text-white">Profile</h2>
        <p class="text-xs text-slate-400 mt-0.5">Update your avatar color, display name, and account email.</p>
      </div>

      <div class="flex items-center gap-4">
        <UserAvatar :name="profile.display_name || '?'" :color="profile.avatar_color" size="lg" />
        <div class="flex flex-wrap gap-2">
          <button
            v-for="color in AVATAR_COLORS"
            :key="color"
            type="button"
            class="h-7 w-7 rounded-full border-2 transition-transform hover:scale-110"
            :class="profile.avatar_color === color ? 'border-white scale-110' : 'border-transparent'"
            :style="{ backgroundColor: color }"
            @click="profile.avatar_color = color"
          />
        </div>
      </div>

      <form class="space-y-4" @submit.prevent="saveProfile">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Display Name</label>
          <input
            v-model="profile.display_name"
            required
            type="text"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
          <input
            v-model="profile.email"
            required
            autocomplete="email"
            type="email"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div v-if="emailChanged">
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Current Password <span class="text-slate-400 font-normal">(required to change email)</span>
          </label>
          <input
            v-model="profile.current_password"
            required
            autocomplete="current-password"
            type="password"
            placeholder="Enter your current password"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <button
          type="submit"
          :disabled="savingProfile"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingProfile ? 'Saving...' : 'Save Profile' }}
        </button>
      </form>
    </section>

    <!-- Change Password -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-4">
      <div>
        <h2 class="text-lg font-bold text-white">Change Password</h2>
        <p class="text-xs text-slate-400 mt-0.5">Choose a strong password of at least 8 characters.</p>
      </div>
      <form class="space-y-3" @submit.prevent="changePassword">
        <input
          v-model="passwords.current_password"
          required
          autocomplete="current-password"
          type="password"
          placeholder="Current password"
          class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <input
          v-model="passwords.new_password"
          required
          minlength="8"
          autocomplete="new-password"
          type="password"
          placeholder="New password (min 8 characters)"
          class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          type="submit"
          :disabled="savingPassword"
          class="px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingPassword ? 'Updating...' : 'Update Password' }}
        </button>
      </form>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { User } from '@/types'
import { AVATAR_COLORS } from '@/utils/avatar'

const auth = useAuthStore()
const membersStore = useMembersStore()
const toast = useToastStore()

const profile = reactive({
  display_name: auth.user?.display_name || '',
  email: auth.user?.email || '',
  current_password: '',
  avatar_color: auth.user?.avatar_color || '#3b82f6',
})

watch(
  () => auth.user,
  (u) => {
    if (!u) return
    profile.display_name = u.display_name
    profile.email = u.email
    profile.avatar_color = u.avatar_color
  }
)

const emailChanged = computed(() => {
  const next = profile.email.trim().toLowerCase()
  const current = (auth.user?.email || '').trim().toLowerCase()
  return Boolean(next) && next !== current
})

const passwords = reactive({
  current_password: '',
  new_password: '',
})

const savingProfile = ref(false)
const savingPassword = ref(false)

async function saveProfile() {
  savingProfile.value = true
  try {
    const payload: {
      display_name: string
      avatar_color: string
      email?: string
      current_password?: string
    } = {
      display_name: profile.display_name.trim(),
      avatar_color: profile.avatar_color,
    }
    if (emailChanged.value) {
      payload.email = profile.email.trim()
      payload.current_password = profile.current_password
    }
    const { data } = await api.put<User>('/profile', payload)
    auth.updateLocalUser(data)
    profile.email = data.email
    profile.current_password = ''
    membersStore.fetchMembers().catch(() => {})
    toast.success('Profile updated')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save profile'))
  } finally {
    savingProfile.value = false
  }
}

async function changePassword() {
  savingPassword.value = true
  try {
    await api.put('/profile/password', passwords)
    passwords.current_password = ''
    passwords.new_password = ''
    toast.success('Password updated')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to change password'))
  } finally {
    savingPassword.value = false
  }
}
</script>
