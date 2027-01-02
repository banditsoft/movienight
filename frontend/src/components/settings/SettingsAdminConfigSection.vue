<template>
  <!-- Admin: Branding -->
  <section
    v-if="mode === 'branding'"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-4"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Branding</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Customize the headings and optional sidebar logo shown to all members. Changes apply immediately.
      </p>
    </div>

    <form class="space-y-4" @submit.prevent="saveBrandingSettings">
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Sidebar Heading</label>
          <input
            v-model="adminForm.sidebar_heading"
            type="text"
            maxlength="100"
            placeholder="Movie Night"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie List Heading</label>
          <input
            v-model="adminForm.movie_list_heading"
            type="text"
            maxlength="100"
            placeholder="Shared Movie List"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      <div>
        <label class="block text-xs font-medium text-slate-300 mb-1.5">Sidebar Logo URL (optional)</label>
        <input
          v-model="adminForm.sidebar_logo_url"
          type="text"
          maxlength="255"
          placeholder="https://example.com/logo.png"
          class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <p class="text-[11px] text-slate-500 mt-1">Leave blank to use the default text/icon header.</p>
      </div>

      <button
        type="submit"
        :disabled="savingBranding"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
      >
        {{ savingBranding ? 'Saving...' : 'Save Branding' }}
      </button>
    </form>
  </section>

  <!-- Admin: Email / SMTP -->
  <section
    v-else-if="mode === 'smtp'"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-4"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Email / SMTP</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Optional. Requires an accessible SMTP mail relay (local host/LAN MTA or external provider).
        Leave Host blank to disable email; the app works fully with copyable invite and password reset links.
      </p>
    </div>

    <form class="space-y-4" @submit.prevent="saveSmtpSettings">
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div class="sm:col-span-2">
          <label class="block text-xs font-medium text-slate-300 mb-1.5">SMTP Host</label>
          <input
            v-model="adminForm.smtp_host"
            type="text"
            maxlength="255"
            placeholder="host.docker.internal or smtp.example.com"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Port</label>
          <input
            v-model.number="adminForm.smtp_port"
            type="number"
            min="1"
            max="65535"
            placeholder="587"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">From Email</label>
          <input
            v-model="adminForm.smtp_from_email"
            type="text"
            maxlength="255"
            placeholder="movienight@example.com"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">From Name (optional)</label>
          <input
            v-model="adminForm.smtp_from_name"
            type="text"
            maxlength="100"
            placeholder="Defaults to sidebar heading"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Username (optional)</label>
          <input
            v-model="adminForm.smtp_username"
            type="text"
            maxlength="255"
            autocomplete="off"
            placeholder="Leave blank for unauthenticated relay"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Password
            <span v-if="adminMeta.smtp_password_set" class="text-emerald-400 font-normal"> · saved</span>
          </label>
          <div class="flex gap-2">
            <input
              v-model="adminSecrets.smtp_password"
              type="password"
              maxlength="512"
              autocomplete="new-password"
              :placeholder="adminMeta.smtp_password_set ? '•••••••• (leave blank to keep)' : 'Optional'"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
            <button
              v-if="adminMeta.smtp_password_set"
              type="button"
              class="px-3 py-2 rounded-xl border border-navy-600 text-xs text-slate-300 hover:bg-navy-800 shrink-0"
              @click="clearSmtpPassword"
            >
              Clear
            </button>
          </div>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-6">
        <label class="inline-flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
          <input v-model="adminForm.smtp_use_tls" type="checkbox" class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500" />
          Use STARTTLS (port 587)
        </label>
        <label class="inline-flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
          <input v-model="adminForm.smtp_use_ssl" type="checkbox" class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500" />
          Use implicit SSL/TLS (port 465)
        </label>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          :disabled="savingSmtp"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingSmtp ? 'Saving...' : 'Save SMTP Settings' }}
        </button>
        <button
          type="button"
          :disabled="sendingTestEmail || !adminMeta.smtp_configured"
          :title="adminMeta.smtp_configured ? 'Send a test email to your account address' : 'Save SMTP Host and From Email first'"
          class="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold disabled:opacity-50 disabled:cursor-not-allowed"
          @click="sendTestEmail"
        >
          <Mail class="h-4 w-4" />
          {{ sendingTestEmail ? 'Sending...' : 'Send Test Email' }}
        </button>
        <span class="text-xs text-slate-400">
          Status: {{ adminMeta.smtp_configured ? 'Configured' : 'Disabled — save host & from email to enable test' }}
        </span>
      </div>
    </form>
  </section>

  <!-- Admin: Integrations (TMDB & Web Push Contact) -->
  <section
    v-else-if="mode === 'integrations'"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-4"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Integrations</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Optional TMDB movie metadata lookup and Web Push contact email.
        Stored secrets are masked and excluded from JSON backup downloads.
      </p>
    </div>

    <form class="space-y-4" @submit.prevent="saveIntegrationSettings">
      <div>
        <label class="block text-xs font-medium text-slate-300 mb-1.5">
          TMDB API v3 Key
          <span v-if="adminMeta.tmdb_api_key_set" class="text-emerald-400 font-normal"> · saved</span>
        </label>
        <div class="flex gap-2">
          <input
            v-model="adminSecrets.tmdb_api_key"
            type="password"
            maxlength="255"
            autocomplete="new-password"
            :placeholder="adminMeta.tmdb_api_key_set ? '•••••••• (leave blank to keep)' : 'Enter TMDB v3 API key'"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <button
            v-if="adminMeta.tmdb_api_key_set"
            type="button"
            class="px-3 py-2 rounded-xl border border-navy-600 text-xs text-slate-300 hover:bg-navy-800 shrink-0"
            @click="clearTmdbKey"
          >
            Clear
          </button>
        </div>
        <p class="text-[11px] text-slate-500 mt-1">
          Enables movie search and poster/metadata import. Leave blank to add movies manually.
        </p>
      </div>

      <div>
        <label class="block text-xs font-medium text-slate-300 mb-1.5">Web Push Contact Email (VAPID Subject)</label>
        <input
          v-model="adminForm.vapid_subject"
          type="text"
          maxlength="255"
          placeholder="mailto:you@yourdomain.com"
          class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <p class="text-[11px] text-slate-500 mt-1">
          Optional contact URI sent with Web Push notifications. Defaults to your app base URL when blank.
        </p>
      </div>

      <button
        type="submit"
        :disabled="savingIntegrations"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
      >
        {{ savingIntegrations ? 'Saving...' : 'Save Integrations' }}
      </button>
    </form>
  </section>

  <!-- Admin: Sessions -->
  <section
    v-else-if="mode === 'sessions'"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Sessions</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Control how long new logins stay signed in or force all devices to sign in again.
      </p>
    </div>

    <form class="flex flex-col sm:flex-row sm:items-end gap-3" @submit.prevent="saveSessionSettings">
      <div class="max-w-xs flex-1">
        <label class="block text-xs font-medium text-slate-300 mb-1.5">
          Session duration
        </label>
        <select
          v-model.number="adminForm.session_expire_days"
          class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        >
          <option v-for="d in sessionDurationOptions" :key="d" :value="d">
            {{ d }} day{{ d === 1 ? '' : 's' }}
          </option>
        </select>
      </div>
      <button
        type="submit"
        :disabled="savingSessions"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
      >
        {{ savingSessions ? 'Saving...' : 'Save Session Limit' }}
      </button>
    </form>
    <p class="text-[11px] text-slate-500 -mt-3">
      Applies to new logins only — existing sessions keep their current expiry.
    </p>

    <div class="pt-4 border-t border-navy-700/70 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <div class="text-sm font-medium text-slate-200">Log Out All Sessions</div>
        <div class="text-xs text-slate-400">
          Immediately signs out every member on all devices, including this one.
        </div>
      </div>
      <button
        type="button"
        :disabled="loggingOutAll"
        class="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl border border-rose-500/40 bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 text-sm font-semibold disabled:opacity-50 shrink-0"
        @click="logoutAllSessions"
      >
        {{ loggingOutAll ? 'Signing out...' : 'Log Out All Sessions' }}
      </button>
    </div>
  </section>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Mail } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { AdminSettingsResponse } from '@/types'

const props = defineProps<{
  mode: 'branding' | 'smtp' | 'integrations' | 'sessions'
  settings: AdminSettingsResponse | null
}>()

const emit = defineEmits<{
  (e: 'updated', data: AdminSettingsResponse): void
}>()

const auth = useAuthStore()
const router = useRouter()
const toast = useToastStore()

const sessionDurationOptions = [1, 7, 14, 30, 90]

const adminForm = reactive({
  sidebar_heading: 'Movie Night',
  movie_list_heading: 'Shared Movie List',
  sidebar_logo_url: '',
  smtp_host: '',
  smtp_port: 587,
  smtp_username: '',
  smtp_from_email: '',
  smtp_from_name: '',
  smtp_use_tls: true,
  smtp_use_ssl: false,
  vapid_subject: '',
  session_expire_days: 30,
})

const adminSecrets = reactive({
  smtp_password: '',
  tmdb_api_key: '',
})

const adminMeta = reactive({
  smtp_password_set: false,
  smtp_configured: false,
  tmdb_api_key_set: false,
  tmdb_configured: false,
})

const savingBranding = ref(false)
const savingSmtp = ref(false)
const savingIntegrations = ref(false)
const savingSessions = ref(false)
const loggingOutAll = ref(false)
const sendingTestEmail = ref(false)

function syncFromProps(data: AdminSettingsResponse | null) {
  if (!data) return
  adminForm.sidebar_heading = data.sidebar_heading
  adminForm.movie_list_heading = data.movie_list_heading
  adminForm.sidebar_logo_url = data.sidebar_logo_url
  adminForm.smtp_host = data.smtp_host
  adminForm.smtp_port = data.smtp_port
  adminForm.smtp_username = data.smtp_username
  adminForm.smtp_from_email = data.smtp_from_email
  adminForm.smtp_from_name = data.smtp_from_name
  adminForm.smtp_use_tls = data.smtp_use_tls
  adminForm.smtp_use_ssl = data.smtp_use_ssl
  adminForm.vapid_subject = data.vapid_subject
  adminForm.session_expire_days = data.session_expire_days
  adminMeta.smtp_password_set = data.smtp_password_set
  adminMeta.smtp_configured = data.smtp_configured
  adminMeta.tmdb_api_key_set = data.tmdb_api_key_set
  adminMeta.tmdb_configured = data.tmdb_configured
}

watch(() => props.settings, syncFromProps, { immediate: true })

async function saveBrandingSettings() {
  savingBranding.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      sidebar_heading: adminForm.sidebar_heading,
      movie_list_heading: adminForm.movie_list_heading,
      sidebar_logo_url: adminForm.sidebar_logo_url,
    })
    syncFromProps(data)
    emit('updated', data)
    toast.success('Branding settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save branding settings'))
  } finally {
    savingBranding.value = false
  }
}

async function saveSmtpSettings() {
  savingSmtp.value = true
  try {
    const payload: Record<string, unknown> = {
      smtp_host: adminForm.smtp_host,
      smtp_port: Number(adminForm.smtp_port) || 587,
      smtp_username: adminForm.smtp_username,
      smtp_from_email: adminForm.smtp_from_email,
      smtp_from_name: adminForm.smtp_from_name,
      smtp_use_tls: adminForm.smtp_use_tls,
      smtp_use_ssl: adminForm.smtp_use_ssl,
    }
    if (adminSecrets.smtp_password) {
      payload.smtp_password = adminSecrets.smtp_password
    }
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', payload)
    adminSecrets.smtp_password = ''
    syncFromProps(data)
    emit('updated', data)
    toast.success('SMTP settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save SMTP settings'))
  } finally {
    savingSmtp.value = false
  }
}

async function clearSmtpPassword() {
  savingSmtp.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      clear_smtp_password: true,
    })
    adminSecrets.smtp_password = ''
    syncFromProps(data)
    emit('updated', data)
    toast.success('SMTP password cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear SMTP password'))
  } finally {
    savingSmtp.value = false
  }
}

async function saveIntegrationSettings() {
  savingIntegrations.value = true
  try {
    const payload: Record<string, unknown> = {
      vapid_subject: adminForm.vapid_subject,
    }
    if (adminSecrets.tmdb_api_key.trim()) {
      payload.tmdb_api_key = adminSecrets.tmdb_api_key.trim()
    }
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', payload)
    adminSecrets.tmdb_api_key = ''
    syncFromProps(data)
    emit('updated', data)
    toast.success('Integration settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save integration settings'))
  } finally {
    savingIntegrations.value = false
  }
}

async function clearTmdbKey() {
  savingIntegrations.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      clear_tmdb_api_key: true,
    })
    adminSecrets.tmdb_api_key = ''
    syncFromProps(data)
    emit('updated', data)
    toast.success('TMDB API key cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear TMDB API key'))
  } finally {
    savingIntegrations.value = false
  }
}

async function saveSessionSettings() {
  savingSessions.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      session_expire_days: adminForm.session_expire_days,
    })
    syncFromProps(data)
    emit('updated', data)
    toast.success(`Session duration set to ${data.session_expire_days} day${data.session_expire_days === 1 ? '' : 's'}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save session duration'))
  } finally {
    savingSessions.value = false
  }
}

async function logoutAllSessions() {
  if (!window.confirm('Sign out all members on every device, including yourself?')) return
  loggingOutAll.value = true
  try {
    await api.post('/admin/sessions/logout-all')
    auth.clearSession()
    await router.replace('/login')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to log out all sessions'))
  } finally {
    loggingOutAll.value = false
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
</script>
