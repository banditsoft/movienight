<template>
  <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5">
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

      <div
        v-if="isAndroidApp"
        class="rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3 space-y-2.5"
      >
        <p class="text-xs text-slate-300">
          Running in the Movie Night Android app. Manage server connection and background
          notification polling in Android App Settings
          <span class="text-slate-400">
            (Background alerts: {{ androidNotifEnabled ? 'Enabled' : 'Disabled' }})
          </span>.
        </p>
        <button
          type="button"
          class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold"
          @click="openAndroidAppSettings"
        >
          Open Android App Settings
        </button>
      </div>
      <p
        v-else-if="!pushServerConfigured"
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
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, reactive, ref } from 'vue'
import { api, extractApiError } from '@/services/api'
import { useToastStore } from '@/stores/toast'
import type { PushStatusResponse, UserSettings } from '@/types'
import {
  getExistingPushSubscription,
  isPushSupported,
  subscribeToWebPush,
  unsubscribeFromWebPush,
} from '@/utils/push'

const toast = useToastStore()

const prefs = reactive<UserSettings>({
  notification_new_movies: true,
  notification_new_ratings: false,
  notification_new_reviews: false,
})
const savingPrefs = ref(false)

const preferenceItems: { key: keyof UserSettings; title: string; desc: string }[] = [
  { key: 'notification_new_movies', title: 'New movies added', desc: 'Alert when a member adds a movie to the list.' },
  { key: 'notification_new_ratings', title: 'New ratings', desc: 'Alert when someone rates a movie you have rated.' },
  { key: 'notification_new_reviews', title: 'New reviews', desc: 'Alert when a new short review is posted.' },
]

const isAndroidApp = typeof window !== 'undefined' && Boolean(window.MovieNightAndroid)
const androidNotifEnabled = ref(
  isAndroidApp ? Boolean(window.MovieNightAndroid?.isNotificationsEnabled()) : false
)

function refreshAndroidStatus() {
  if (isAndroidApp) {
    androidNotifEnabled.value = Boolean(window.MovieNightAndroid?.isNotificationsEnabled())
  }
}

function openAndroidAppSettings() {
  window.MovieNightAndroid?.openAppSettings()
}

const pushServerConfigured = ref(false)
const pushBrowserSupported = isPushSupported()
const pushSubscribed = ref(false)
const pushBusy = ref(false)

async function loadNotificationSettings() {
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

onMounted(() => {
  loadNotificationSettings()
  if (typeof document !== 'undefined' && isAndroidApp) {
    document.addEventListener('visibilitychange', refreshAndroidStatus)
    window.addEventListener('focus', refreshAndroidStatus)
  }
})

onUnmounted(() => {
  if (typeof document !== 'undefined' && isAndroidApp) {
    document.removeEventListener('visibilitychange', refreshAndroidStatus)
    window.removeEventListener('focus', refreshAndroidStatus)
  }
})
</script>
