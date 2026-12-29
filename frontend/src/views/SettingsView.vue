<template>
  <div class="max-w-2xl space-y-6">
    <div>
      <h1 class="text-3xl font-bold tracking-tight text-white">Settings</h1>
      <p class="text-slate-300 mt-1 text-[15px]">Manage your profile, password, and notification preferences.</p>
    </div>

    <!-- Profile -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <h2 class="text-lg font-bold text-white">Profile</h2>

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
          <label class="block text-xs font-medium text-slate-400 mb-1.5">Email</label>
          <input
            :value="auth.user?.email"
            disabled
            type="email"
            class="w-full rounded-xl bg-navy-900/50 border border-navy-800 px-3.5 py-2.5 text-sm text-slate-400 cursor-not-allowed"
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

    <!-- Notification Preferences -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
      <div>
        <h2 class="text-lg font-bold text-white">Notification Preferences</h2>
        <p class="text-xs text-slate-400 mt-0.5">Saved now and used when in-app/email notifications roll out in Stage 6.</p>
      </div>

      <div class="space-y-3">
        <label
          v-for="item in preferenceItems"
          :key="item.key"
          class="flex items-center justify-between gap-4 rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3 cursor-pointer"
        >
          <div>
            <div class="text-sm font-medium text-white">{{ item.title }}</div>
            <div class="text-xs text-slate-400">{{ item.desc }}</div>
          </div>
          <button
            type="button"
            role="switch"
            :aria-checked="prefs[item.key]"
            class="relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors"
            :class="prefs[item.key] ? 'bg-emerald-500' : 'bg-navy-700'"
            @click="prefs[item.key] = !prefs[item.key]"
          >
            <span
              class="inline-block h-4 w-4 rounded-full bg-white shadow transition-transform"
              :class="prefs[item.key] ? 'translate-x-6' : 'translate-x-1'"
            />
          </button>
        </label>
      </div>

      <button
        type="button"
        :disabled="savingPrefs"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        @click="savePreferences"
      >
        {{ savingPrefs ? 'Saving...' : 'Save Preferences' }}
      </button>
    </section>

    <!-- Change Password -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
      <h2 class="text-lg font-bold text-white">Change Password</h2>
      <form class="space-y-3" @submit.prevent="changePassword">
        <input
          v-model="passwords.current_password"
          required
          type="password"
          placeholder="Current password"
          class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <input
          v-model="passwords.new_password"
          required
          minlength="8"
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
import { onMounted, reactive, ref } from 'vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { User, UserSettings } from '@/types'
import { AVATAR_COLORS } from '@/utils/avatar'

const auth = useAuthStore()
const membersStore = useMembersStore()
const toast = useToastStore()

const profile = reactive({
  display_name: auth.user?.display_name || '',
  avatar_color: auth.user?.avatar_color || '#3b82f6',
})

const prefs = reactive<UserSettings>({
  notification_new_movies: true,
  notification_new_ratings: false,
  notification_new_reviews: false,
})

const passwords = reactive({
  current_password: '',
  new_password: '',
})

const savingProfile = ref(false)
const savingPrefs = ref(false)
const savingPassword = ref(false)

const preferenceItems: { key: keyof UserSettings; title: string; desc: string }[] = [
  { key: 'notification_new_movies', title: 'New movies added', desc: 'Alert when a member adds a movie to the list.' },
  { key: 'notification_new_ratings', title: 'New ratings', desc: 'Alert when someone rates a movie you have rated.' },
  { key: 'notification_new_reviews', title: 'New reviews', desc: 'Alert when a new short review is posted.' },
]

async function loadSettings() {
  try {
    const { data } = await api.get<UserSettings>('/profile/settings')
    Object.assign(prefs, data)
  } catch {
    // Keep defaults
  }
}

async function saveProfile() {
  savingProfile.value = true
  try {
    const { data } = await api.put<User>('/profile', {
      display_name: profile.display_name.trim(),
      avatar_color: profile.avatar_color,
    })
    auth.updateLocalUser(data)
    membersStore.fetchMembers().catch(() => {})
    toast.success('Profile updated')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save profile'))
  } finally {
    savingProfile.value = false
  }
}

async function savePreferences() {
  savingPrefs.value = true
  try {
    const { data } = await api.put<UserSettings>('/profile/settings', prefs)
    Object.assign(prefs, data)
    toast.success('Preferences saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save preferences'))
  } finally {
    savingPrefs.value = false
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

onMounted(loadSettings)
</script>
