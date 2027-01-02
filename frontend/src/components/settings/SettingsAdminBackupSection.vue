<template>
  <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5">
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
        <span>{{ restoringBackup ? 'Restoring...' : 'Restore Backup (.json)' }}</span>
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
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { AlertTriangle, Download, Upload } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { User } from '@/types'

const emit = defineEmits<{
  (e: 'restored'): void
}>()

const auth = useAuthStore()
const groupsStore = useGroupsStore()
const membersStore = useMembersStore()
const router = useRouter()
const toast = useToastStore()

const exportingBackup = ref(false)
const restoringBackup = ref(false)
const backupBusy = computed(() => exportingBackup.value || restoringBackup.value)
const selectedBackupFile = ref<File | null>(null)
const backupFileInput = ref<HTMLInputElement | null>(null)

function onBackupFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  selectedBackupFile.value = input.files?.[0] ?? null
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
      await groupsStore.fetchGroups()
      if (groupsStore.hasGroups) {
        membersStore.fetchMembers().catch(() => {})
      }
      emit('restored')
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
</script>
