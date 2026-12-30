<template>
  <div class="max-w-2xl space-y-6">
    <div>
      <h1 class="text-3xl font-bold tracking-tight text-white">Settings</h1>
      <p class="text-slate-300 mt-1 text-[15px]">Manage your profile, appearance, password, and notification preferences.</p>
    </div>

    <!-- Appearance -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-lg font-bold text-white">Appearance</h2>
        <p class="text-xs text-slate-400 mt-0.5">Choose light, dark, or match your device, plus an accent color theme.</p>
      </div>

      <div>
        <div class="text-xs font-medium text-slate-300 mb-2">Theme Mode</div>
        <div class="grid grid-cols-3 gap-2 max-w-sm">
          <button
            v-for="opt in modeOptions"
            :key="opt.id"
            type="button"
            class="inline-flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition-colors"
            :class="themeStore.mode === opt.id
              ? 'bg-brand-500 border-brand-500 text-white shadow-sm'
              : 'bg-navy-900 border-navy-700 text-slate-300 hover:bg-navy-800'"
            @click="themeStore.setMode(opt.id)"
          >
            <component :is="opt.icon" class="h-4 w-4" />
            <span>{{ opt.label }}</span>
          </button>
        </div>
      </div>

      <div>
        <div class="text-xs font-medium text-slate-300 mb-2">Accent Color</div>
        <div class="flex flex-wrap gap-2.5">
          <button
            v-for="opt in ACCENT_OPTIONS"
            :key="opt.id"
            type="button"
            class="h-8 w-8 rounded-full border-2 transition-transform hover:scale-110"
            :class="themeStore.accent === opt.id ? 'border-slate-100 ring-2 ring-brand-500/40 scale-110' : 'border-transparent'"
            :style="{ backgroundColor: opt.swatch }"
            :title="opt.label"
            :aria-label="`${opt.label} accent theme`"
            @click="themeStore.setAccent(opt.id)"
          />
        </div>
      </div>

      <div>
        <label for="movies-per-page" class="block text-xs font-medium text-slate-300 mb-2">
          Movies per page
        </label>
        <select
          id="movies-per-page"
          :value="moviesStore.pageSize"
          class="w-full max-w-xs rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          @change="onPageSizeChange"
        >
          <option v-for="size in PAGE_SIZE_OPTIONS" :key="size" :value="size">
            {{ size }} movies per page
          </option>
        </select>
        <p class="text-[11px] text-slate-400 mt-1.5">
          Applies immediately to your shared movie list on this device.
        </p>
      </div>
    </section>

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

    <!-- Notification Preferences -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-lg font-bold text-white">Notification Preferences</h2>
        <p class="text-xs text-slate-400 mt-0.5">Choose which events create in-app and push notifications.</p>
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

      <!-- Mobile / PWA Push Notifications -->
      <div class="pt-4 border-t border-navy-700/70 space-y-3">
        <div>
          <h3 class="text-sm font-semibold text-white">Push Notifications (This Device)</h3>
          <p class="text-xs text-slate-400 mt-0.5">
            Receive alerts on mobile or desktop even when Movie Night is closed.
          </p>
        </div>

        <p
          v-if="!pushServerConfigured"
          class="text-xs text-slate-400 rounded-xl bg-navy-900 border border-navy-700/70 px-3.5 py-2.5"
        >
          Push notifications aren't configured on this server yet. In-app notifications still work.
        </p>
        <p
          v-else-if="!pushBrowserSupported"
          class="text-xs text-slate-400 rounded-xl bg-navy-900 border border-navy-700/70 px-3.5 py-2.5"
        >
          This browser doesn't support Web Push. On iOS, install Movie Night to your Home Screen first.
        </p>
        <div v-else class="flex flex-wrap items-center gap-2.5">
          <button
            v-if="!pushSubscribed"
            type="button"
            :disabled="pushBusy"
            class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold disabled:opacity-50"
            @click="enablePush"
          >
            {{ pushBusy ? 'Enabling...' : 'Enable Push Notifications' }}
          </button>
          <template v-else>
            <button
              type="button"
              :disabled="pushBusy"
              class="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-slate-100 text-xs font-semibold disabled:opacity-50"
              @click="sendTestPush"
            >
              Send Test Notification
            </button>
            <button
              type="button"
              :disabled="pushBusy"
              class="px-4 py-2 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 text-slate-300 hover:text-white text-xs font-semibold disabled:opacity-50"
              @click="disablePush"
            >
              Disable on This Device
            </button>
          </template>
          <span v-if="pushSubscribed" class="text-xs text-emerald-400">
            Enabled on this device
          </span>
        </div>
      </div>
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

    <!-- Admin: Backup & Restore -->
    <section
      v-if="auth.isAdmin"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Backup &amp; Restore</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Admin only. Export the entire database as a JSON backup or restore from a previous backup file.
        </p>
      </div>

      <div class="rounded-xl bg-amber-500/10 border border-amber-500/30 px-4 py-3 text-xs text-amber-200 flex gap-2.5 items-start">
        <AlertTriangle class="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
        <p>
          <span class="font-semibold text-amber-100">Store backups securely.</span>
          Exported files contain sensitive server data including password hashes, invites, push subscriptions,
          and server secrets (<code class="font-mono">SECRET_KEY</code> and VAPID keys).
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <button
          type="button"
          :disabled="backupBusy"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          @click="exportBackup"
        >
          <Download class="h-4 w-4" />
          <span>{{ exportingBackup ? 'Exporting...' : 'Export Backup (.json)' }}</span>
        </button>

        <label
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold cursor-pointer"
          :class="{ 'opacity-50 pointer-events-none': backupBusy }"
        >
          <Upload class="h-4 w-4" />
          <span>{{ restoringBackup ? 'Restoring...' : 'Select Backup File' }}</span>
          <input
            ref="backupFileInput"
            type="file"
            accept=".json,application/json"
            class="sr-only"
            :disabled="backupBusy"
            @change="onBackupFileSelected"
          />
        </label>
      </div>

      <div
        v-if="selectedBackupFile"
        class="rounded-xl bg-red-500/10 border border-red-500/30 p-4 space-y-3"
      >
        <div class="text-sm text-red-100">
          Ready to restore <span class="font-semibold">{{ selectedBackupFile.name }}</span>.
          This will <span class="font-semibold">replace all existing data</span> in the database.
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            :disabled="backupBusy"
            class="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-semibold disabled:opacity-50"
            @click="confirmRestoreBackup"
          >
            {{ restoringBackup ? 'Restoring...' : 'Overwrite & Restore' }}
          </button>
          <button
            type="button"
            :disabled="backupBusy"
            class="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-slate-200 text-xs font-semibold disabled:opacity-50"
            @click="clearSelectedBackupFile"
          >
            Cancel
          </button>
        </div>
      </div>
    </section>

    <!-- Admin: Email / SMTP -->
    <section
      v-if="auth.isAdmin"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Email / SMTP (Admin)</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Optional. Requires an accessible SMTP mail relay configured via environment variables
          (<code class="font-mono">SMTP_HOST</code>, <code class="font-mono">SMTP_FROM_EMAIL</code>).
          Without SMTP, the app works fully with copyable invite and password reset links.
        </p>
      </div>

      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3">
        <div class="text-sm">
          <div class="flex items-center gap-2 font-medium text-white">
            <Mail class="h-4 w-4 text-slate-300" />
            <span>{{ emailStatus?.configured ? 'SMTP relay configured' : 'SMTP not configured' }}</span>
          </div>
          <p v-if="emailStatus?.configured" class="text-xs text-slate-400 mt-0.5">
            {{ emailStatus.host }}:{{ emailStatus.port }} · From {{ emailStatus.from_email }}
            ({{ emailStatus.use_ssl ? 'SSL/TLS' : emailStatus.use_tls ? 'STARTTLS' : 'Plain' }})
          </p>
          <p v-else class="text-xs text-slate-400 mt-0.5">
            Set <code class="font-mono">SMTP_HOST</code> and <code class="font-mono">SMTP_FROM_EMAIL</code>
            in <code class="font-mono">.env</code> to automatically email invite and password reset links.
          </p>
        </div>

        <button
          v-if="emailStatus?.configured"
          type="button"
          :disabled="sendingTestEmail"
          class="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50 shrink-0"
          @click="sendTestEmail"
        >
          <Mail class="h-4 w-4" />
          {{ sendingTestEmail ? 'Sending...' : 'Send Test Email' }}
        </button>
      </div>
    </section>

    <!-- Admin: Movie Night Picker Settings -->
    <section
      v-if="auth.isAdmin"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Movie Night Picker (Admin)</h2>
        <p class="text-xs text-slate-400">
          Configure how many movies each member can nominate per group poll and manage pick history.
        </p>
      </div>

      <form class="flex flex-col sm:flex-row sm:items-end gap-3" @submit.prevent="savePickerSettings">
        <div class="max-w-xs flex-1">
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Max nominations per user (1–5)
          </label>
          <select
            v-model.number="pickerMaxNominations"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option v-for="n in 5" :key="n" :value="n">
              {{ n }} movie{{ n === 1 ? '' : 's' }} per user
            </option>
          </select>
        </div>
        <button
          type="submit"
          :disabled="savingPickerSettings"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingPickerSettings ? 'Saving...' : 'Save Picker Setting' }}
        </button>
      </form>

      <div class="pt-4 border-t border-navy-700/70 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div class="text-sm font-medium text-slate-200">Clear Group Pick History</div>
          <div class="text-xs text-slate-400">
            Removes all past group picker results. Does not affect an active open poll.
          </div>
        </div>
        <button
          type="button"
          :disabled="clearingPickerHistory"
          class="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl border border-rose-500/40 bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 text-sm font-semibold disabled:opacity-50"
          @click="clearPickerHistory"
        >
          <Trash2 class="h-4 w-4" />
          {{ clearingPickerHistory ? 'Clearing...' : 'Clear All History' }}
        </button>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { AlertTriangle, Download, Mail, Monitor, Moon, Sun, Trash2, Upload } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { PAGE_SIZE_OPTIONS, useMoviesStore } from '@/stores/movies'
import { ACCENT_OPTIONS, useThemeStore, type ThemeMode } from '@/stores/theme'
import { useToastStore } from '@/stores/toast'
import type { EmailStatusResponse, PickerSettingsResponse, PushStatusResponse, User, UserSettings } from '@/types'
import { AVATAR_COLORS } from '@/utils/avatar'
import {
  getExistingPushSubscription,
  isPushSupported,
  subscribeToWebPush,
  unsubscribeFromWebPush,
} from '@/utils/push'

const auth = useAuthStore()
const router = useRouter()
const membersStore = useMembersStore()
const moviesStore = useMoviesStore()
const themeStore = useThemeStore()
const toast = useToastStore()

const modeOptions: { id: ThemeMode; label: string; icon: typeof Moon }[] = [
  { id: 'dark', label: 'Dark', icon: Moon },
  { id: 'light', label: 'Light', icon: Sun },
  { id: 'system', label: 'System', icon: Monitor },
]

async function onPageSizeChange(event: Event) {
  const target = event.target as HTMLSelectElement
  const next = Number(target.value)
  if (!Number.isFinite(next)) return
  try {
    await moviesStore.setPageSize(next)
    toast.success(`Showing ${next} movies per page`)
  } catch {
    toast.error('Could not update movies per page')
  }
}

const profile = reactive({
  display_name: auth.user?.display_name || '',
  email: auth.user?.email || '',
  current_password: '',
  avatar_color: auth.user?.avatar_color || '#3b82f6',
})

const emailChanged = computed(() => {
  const next = profile.email.trim().toLowerCase()
  const current = (auth.user?.email || '').trim().toLowerCase()
  return Boolean(next) && next !== current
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

const exportingBackup = ref(false)
const restoringBackup = ref(false)
const backupBusy = computed(() => exportingBackup.value || restoringBackup.value)
const selectedBackupFile = ref<File | null>(null)
const backupFileInput = ref<HTMLInputElement | null>(null)

const pushServerConfigured = ref(false)
const pushBrowserSupported = isPushSupported()
const pushSubscribed = ref(false)
const pushBusy = ref(false)

const pickerMaxNominations = ref(1)
const savingPickerSettings = ref(false)
const clearingPickerHistory = ref(false)

const emailStatus = ref<EmailStatusResponse | null>(null)
const sendingTestEmail = ref(false)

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

  try {
    const { data } = await api.get<PushStatusResponse>('/notifications/push/status')
    pushServerConfigured.value = data.configured
  } catch {
    pushServerConfigured.value = false
  }

  if (pushBrowserSupported) {
    const existing = await getExistingPushSubscription()
    pushSubscribed.value = Boolean(existing)
  }

  if (auth.isAdmin) {
    try {
      const { data } = await api.get<PickerSettingsResponse>('/picker/settings')
      pickerMaxNominations.value = data.max_nominations
    } catch {
      // Keep default
    }

    try {
      const { data } = await api.get<EmailStatusResponse>('/admin/email/status')
      emailStatus.value = data
    } catch {
      emailStatus.value = null
    }
  }
}

async function sendTestEmail() {
  sendingTestEmail.value = true
  try {
    const { data } = await api.post<{ ok: boolean; sent_to: string }>('/admin/email/test')
    toast.success(`Test email sent to ${data.sent_to}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to send test email'))
  } finally {
    sendingTestEmail.value = false
  }
}

async function savePickerSettings() {
  savingPickerSettings.value = true
  try {
    const { data } = await api.put<PickerSettingsResponse>('/picker/settings', {
      max_nominations: pickerMaxNominations.value,
    })
    pickerMaxNominations.value = data.max_nominations
    toast.success('Picker settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save picker settings'))
  } finally {
    savingPickerSettings.value = false
  }
}

async function clearPickerHistory() {
  if (!window.confirm('Clear all group pick history? This cannot be undone.')) return
  clearingPickerHistory.value = true
  try {
    await api.delete('/picker/history')
    toast.success('Group pick history cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear picker history'))
  } finally {
    clearingPickerHistory.value = false
  }
}

async function enablePush() {
  pushBusy.value = true
  try {
    await subscribeToWebPush()
    pushSubscribed.value = true
    toast.success('Push notifications enabled on this device')
  } catch (err) {
    const msg = err instanceof Error ? err.message : extractApiError(err, 'Failed to enable push notifications')
    toast.error(msg)
  } finally {
    pushBusy.value = false
  }
}

async function disablePush() {
  pushBusy.value = true
  try {
    await unsubscribeFromWebPush()
    pushSubscribed.value = false
    toast.success('Push notifications disabled on this device')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to disable push notifications'))
  } finally {
    pushBusy.value = false
  }
}

async function sendTestPush() {
  pushBusy.value = true
  try {
    const { data } = await api.post<{ sent: number }>('/notifications/push/test')
    if (data.sent > 0) {
      toast.success('Test notification sent')
    } else {
      toast.error('No active push subscription found on the server')
    }
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to send test notification'))
  } finally {
    pushBusy.value = false
  }
}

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

function onBackupFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  selectedBackupFile.value = file
}

function clearSelectedBackupFile() {
  selectedBackupFile.value = null
  if (backupFileInput.value) {
    backupFileInput.value.value = ''
  }
}

async function exportBackup() {
  exportingBackup.value = true
  try {
    const response = await api.get<Blob>('/admin/backup/export', { responseType: 'blob' })
    const disposition = response.headers['content-disposition'] as string | undefined
    const match = disposition?.match(/filename="?([^"]+)"?/)
    const filename = match?.[1] || `movienight-backup-${new Date().toISOString().slice(0, 10)}.json`

    const url = window.URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    toast.success('Backup exported')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to export backup'))
  } finally {
    exportingBackup.value = false
  }
}

async function confirmRestoreBackup() {
  if (!selectedBackupFile.value) return
  restoringBackup.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedBackupFile.value)
    const { data } = await api.post<{ message: string; total_rows: number }>(
      '/admin/backup/import',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } },
    )
    clearSelectedBackupFile()
    toast.success(`Backup restored (${data.total_rows} records).`)

    // Verify whether the current session is still valid after SECRET_KEY / user restore.
    try {
      const me = await api.get<User>('/auth/me')
      auth.updateLocalUser(me.data)
      membersStore.fetchMembers().catch(() => {})
      await loadSettings()
    } catch {
      auth.clearSession()
      router.replace('/login')
    }
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to restore backup'))
  } finally {
    restoringBackup.value = false
  }
}

onMounted(loadSettings)
</script>
