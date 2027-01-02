<template>
  <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
      <div>
        <div class="flex items-center gap-2.5">
          <h2 class="text-lg font-bold text-white">All Server Users</h2>
          <span
            v-if="users.length > 0"
            class="px-2 py-0.5 rounded-full bg-navy-800 border border-navy-700 text-[11px] font-semibold text-slate-300"
          >
            {{ users.length }}
          </span>
        </div>
        <p class="text-xs text-slate-400 mt-0.5">
          Manage user accounts across all groups: edit details, toggle Server Admin access, generate password reset links, disable, or permanently delete accounts.
        </p>
      </div>

      <div v-if="users.length >= 6" class="relative w-full sm:w-56 shrink-0">
        <Search class="h-4 w-4 text-slate-400 pointer-events-none absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          v-model="searchQuery"
          type="search"
          placeholder="Filter users..."
          class="w-full rounded-xl bg-navy-900 border border-navy-700 pl-9 pr-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
      </div>
    </div>

    <div v-if="loading && users.length === 0" class="py-8 flex justify-center">
      <div class="h-6 w-6 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <p v-else-if="filteredUsers.length === 0" class="text-sm text-slate-400 py-4 text-center">
      No users match "{{ searchQuery }}".
    </p>

    <template v-else>
      <!-- Mobile Cards -->
      <div class="md:hidden space-y-3">
        <div
          v-for="u in filteredUsers"
          :key="u.id"
          class="rounded-xl border border-navy-700/70 bg-navy-900/60 p-4 space-y-3"
        >
          <div class="flex items-start gap-3">
            <UserAvatar
              :name="u.display_name"
              :color="u.avatar_color"
              size="sm"
              class="shrink-0 mt-0.5"
            />
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-semibold text-white truncate">{{ u.display_name }}</span>
                <span v-if="u.id === auth.user?.id" class="text-[11px] text-slate-400">(you)</span>
              </div>
              <div class="text-xs text-slate-400 truncate">{{ u.email }}</div>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-1.5">
            <span
              v-if="u.is_admin"
              class="px-2 py-0.5 rounded-full bg-brand-500/15 text-brand-500 text-[11px] font-medium"
            >
              Server Admin
            </span>
            <span
              v-else
              class="px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-300 text-[11px] font-medium"
            >
              Member
            </span>
            <span
              v-if="!u.is_active"
              class="px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-400 text-[11px] font-medium"
            >
              Disabled
            </span>
            <span class="text-navy-600 mx-0.5">·</span>
            <template v-if="u.groups.length > 0">
              <span
                v-for="g in u.groups"
                :key="g.id"
                class="px-2 py-0.5 rounded-md bg-navy-800 border border-navy-700 text-[11px] text-slate-200"
              >
                {{ g.name }}<span v-if="g.is_admin && !u.is_admin" class="text-indigo-400 ml-1">★</span>
              </span>
            </template>
            <span
              v-else
              class="px-2 py-0.5 rounded-md bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-300"
            >
              No groups
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-2 pt-2 border-t border-navy-700/60">
            <button
              type="button"
              class="px-2.5 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 border border-navy-700 text-xs text-slate-200 font-medium transition-colors"
              @click="openEditUser(u)"
            >
              Edit
            </button>
            <button
              type="button"
              :disabled="resettingId === u.id"
              class="px-2.5 py-1.5 rounded-lg bg-brand-500/15 hover:bg-brand-500/25 border border-brand-500/30 text-xs text-brand-500 font-medium disabled:opacity-50 transition-colors"
              @click="generateResetLink(u)"
            >
              {{ resettingId === u.id ? 'Generating...' : 'Reset Link' }}
            </button>
            <button
              v-if="u.id !== auth.user?.id"
              type="button"
              :disabled="togglingRoleId === u.id"
              class="px-2.5 py-1.5 rounded-lg border text-xs font-medium disabled:opacity-50 transition-colors"
              :class="u.is_admin
                ? 'bg-amber-500/10 hover:bg-amber-500/20 border-amber-500/30 text-amber-300'
                : 'bg-indigo-500/10 hover:bg-indigo-500/20 border-indigo-500/30 text-indigo-300'"
              @click="toggleServerAdmin(u)"
            >
              {{ u.is_admin ? 'Demote' : 'Make Admin' }}
            </button>
            <button
              v-if="u.id !== auth.user?.id"
              type="button"
              :disabled="togglingStatusId === u.id || deletingId === u.id"
              class="px-2.5 py-1.5 rounded-lg border text-xs font-medium disabled:opacity-50 transition-colors"
              :class="u.is_active
                ? 'bg-rose-500/10 hover:bg-rose-500/20 border-rose-500/30 text-rose-400'
                : 'bg-emerald-500/10 hover:bg-emerald-500/20 border-emerald-500/30 text-emerald-400'"
              @click="toggleStatus(u)"
            >
              {{ u.is_active ? 'Disable' : 'Enable' }}
            </button>
            <button
              v-if="u.id !== auth.user?.id"
              type="button"
              :disabled="deletingId === u.id || togglingStatusId === u.id"
              class="px-2.5 py-1.5 rounded-lg bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 text-xs font-medium text-red-400 disabled:opacity-50 transition-colors"
              @click="deleteAccount(u)"
            >
              {{ deletingId === u.id ? 'Deleting...' : 'Delete' }}
            </button>
          </div>
        </div>
      </div>

      <!-- Desktop Table -->
      <div class="hidden md:block overflow-x-auto rounded-xl border border-navy-700/70">
        <table class="w-full text-left text-sm">
          <thead class="bg-navy-800/70 text-xs text-slate-300">
            <tr>
              <th class="px-4 py-2.5">User</th>
              <th class="px-4 py-2.5">Groups</th>
              <th class="px-4 py-2.5">Role / Status</th>
              <th class="px-4 py-2.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="u in filteredUsers"
              :key="u.id"
              class="border-t border-navy-700/60 bg-navy-900/50"
            >
              <td class="px-4 py-3">
                <div class="flex items-center gap-2.5">
                  <UserAvatar
                    :name="u.display_name"
                    :color="u.avatar_color"
                    size="sm"
                    class="shrink-0"
                  />
                  <div class="min-w-0">
                    <div class="font-medium text-white truncate">{{ u.display_name }}</div>
                    <div class="text-xs text-slate-400 truncate">{{ u.email }}</div>
                  </div>
                </div>
              </td>
              <td class="px-4 py-3">
                <div v-if="u.groups.length > 0" class="flex flex-wrap gap-1">
                  <span
                    v-for="g in u.groups"
                    :key="g.id"
                    class="px-2 py-0.5 rounded-md bg-navy-800 border border-navy-700 text-[11px] text-slate-200"
                  >
                    {{ g.name }}<span v-if="g.is_admin && !u.is_admin" class="text-indigo-400 ml-1">★</span>
                  </span>
                </div>
                <span v-else class="px-2 py-0.5 rounded-md bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-300">
                  No groups
                </span>
              </td>
              <td class="px-4 py-3">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span
                    v-if="u.is_admin"
                    class="px-2 py-0.5 rounded-full bg-brand-500/15 text-brand-500 text-[11px] font-medium"
                  >
                    Server Admin
                  </span>
                  <span
                    v-else
                    class="px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-300 text-[11px] font-medium"
                  >
                    Member
                  </span>
                  <span
                    v-if="!u.is_active"
                    class="px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-400 text-[11px] font-medium"
                  >
                    Disabled
                  </span>
                </div>
              </td>
              <td class="px-4 py-3 text-right space-x-2.5 whitespace-nowrap">
                <button
                  type="button"
                  class="text-xs text-slate-200 hover:text-white hover:underline font-medium"
                  @click="openEditUser(u)"
                >
                  Edit
                </button>
                <button
                  v-if="u.id !== auth.user?.id"
                  type="button"
                  :disabled="togglingRoleId === u.id"
                  class="text-xs font-medium hover:underline disabled:opacity-50"
                  :class="u.is_admin ? 'text-amber-300' : 'text-indigo-300'"
                  @click="toggleServerAdmin(u)"
                >
                  {{ u.is_admin ? 'Demote' : 'Make Server Admin' }}
                </button>
                <button
                  type="button"
                  :disabled="resettingId === u.id"
                  class="text-xs text-brand-500 hover:underline font-medium disabled:opacity-50"
                  @click="generateResetLink(u)"
                >
                  {{ resettingId === u.id ? 'Generating...' : 'Reset Link' }}
                </button>
                <button
                  v-if="u.id !== auth.user?.id"
                  type="button"
                  :disabled="togglingStatusId === u.id || deletingId === u.id"
                  class="text-xs font-medium hover:underline disabled:opacity-50"
                  :class="u.is_active ? 'text-rose-400' : 'text-emerald-400'"
                  @click="toggleStatus(u)"
                >
                  {{ u.is_active ? 'Disable' : 'Enable' }}
                </button>
                <button
                  v-if="u.id !== auth.user?.id"
                  type="button"
                  :disabled="deletingId === u.id || togglingStatusId === u.id"
                  class="text-xs font-medium text-red-400 hover:text-red-300 hover:underline disabled:opacity-50"
                  @click="deleteAccount(u)"
                >
                  {{ deletingId === u.id ? 'Deleting...' : 'Delete' }}
                </button>
                <span v-else class="text-xs text-slate-500">(you)</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- Edit User Modal -->
    <div
      v-if="editingUser"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
      @click.self="editingUser = null"
    >
      <form
        class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-6 shadow-2xl space-y-4"
        @submit.prevent="saveEditUser"
      >
        <div>
          <h3 class="text-lg font-bold text-white">Edit Account</h3>
          <p class="text-xs text-slate-400 mt-1">
            Update display name or email for <strong class="text-slate-200">{{ editingUser.display_name }}</strong>.
          </p>
        </div>

        <div class="space-y-3">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Display Name *</label>
            <input
              v-model="editForm.display_name"
              required
              maxlength="100"
              type="text"
              class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Email Address *</label>
            <input
              v-model="editForm.email"
              required
              maxlength="255"
              type="email"
              class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div class="flex justify-end gap-2 pt-1">
          <button
            type="button"
            class="px-4 py-2 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-navy-800"
            @click="editingUser = null"
          >
            Cancel
          </button>
          <button
            type="submit"
            :disabled="savingEdit || !editForm.display_name.trim() || !editForm.email.trim()"
            class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          >
            {{ savingEdit ? 'Saving...' : 'Save Changes' }}
          </button>
        </div>
      </form>
    </div>

    <!-- Reset Password Link Modal -->
    <div
      v-if="resetLinkModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
      @click.self="resetLinkModal = null"
    >
      <div class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-6 shadow-2xl space-y-4">
        <div>
          <h3 class="text-lg font-bold text-white">Password Reset Link</h3>
          <p class="text-xs text-slate-400 mt-1">
            Share this one-time link with <strong class="text-slate-200">{{ resetLinkModal.memberName }}</strong>.
            It expires {{ formatDate(resetLinkModal.expiresAt) }} and stops working once used.
          </p>
        </div>

        <div class="rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-xs text-slate-200 break-all select-all">
          {{ resetLinkModal.url }}
        </div>

        <div class="flex justify-end gap-2 pt-1">
          <button
            type="button"
            class="px-4 py-2 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-navy-800"
            @click="resetLinkModal = null"
          >
            Close
          </button>
          <button
            type="button"
            class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold"
            @click="copyLink(resetLinkModal.url, 'Reset link copied!')"
          >
            Copy Link
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { Search } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { ServerUser, User } from '@/types'
import { formatDate } from '@/utils/formatDate'

const props = defineProps<{
  users: ServerUser[]
  loading: boolean
}>()

const emit = defineEmits<{
  (e: 'changed'): void
}>()

const auth = useAuthStore()
const membersStore = useMembersStore()
const toast = useToastStore()

const searchQuery = ref('')
const togglingRoleId = ref<number | null>(null)
const togglingStatusId = ref<number | null>(null)
const deletingId = ref<number | null>(null)
const resettingId = ref<number | null>(null)

const editingUser = ref<ServerUser | null>(null)
const editForm = reactive({ display_name: '', email: '' })
const savingEdit = ref(false)
const resetLinkModal = ref<{ memberName: string; url: string; expiresAt: string } | null>(null)

const filteredUsers = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return props.users
  return props.users.filter(
    (u) =>
      u.display_name.toLowerCase().includes(q) ||
      u.email.toLowerCase().includes(q) ||
      u.groups.some((g) => g.name.toLowerCase().includes(q))
  )
})

function openEditUser(u: ServerUser) {
  editingUser.value = u
  editForm.display_name = u.display_name
  editForm.email = u.email
}

async function saveEditUser() {
  if (!editingUser.value) return
  savingEdit.value = true
  try {
    const { data } = await api.put<User>(`/admin/users/${editingUser.value.id}`, {
      display_name: editForm.display_name.trim(),
      email: editForm.email.trim(),
    })
    if (auth.user && data.id === auth.user.id) {
      auth.updateLocalUser(data)
    }
    editingUser.value = null
    emit('changed')
    membersStore.fetchMembers().catch(() => {})
    toast.success(`Updated "${data.display_name}"`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update account'))
  } finally {
    savingEdit.value = false
  }
}

async function toggleServerAdmin(u: ServerUser) {
  const nextAdmin = !u.is_admin
  const prompt = nextAdmin
    ? `Give "${u.display_name}" full Server Admin access across all groups and settings?`
    : `Remove Server Admin access from "${u.display_name}"?`
  if (!window.confirm(prompt)) return

  togglingRoleId.value = u.id
  try {
    await api.put(`/admin/users/${u.id}/role`, { is_admin: nextAdmin })
    emit('changed')
    toast.success(`${u.display_name} is now ${nextAdmin ? 'a Server Admin' : 'a regular member'}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update role'))
  } finally {
    togglingRoleId.value = null
  }
}

async function toggleStatus(u: ServerUser) {
  const nextActive = !u.is_active
  if (!nextActive && !window.confirm(`Disable "${u.display_name}"? They will not be able to sign in to any group until re-enabled.`)) {
    return
  }
  togglingStatusId.value = u.id
  try {
    await api.put(`/admin/users/${u.id}/status`, { is_active: nextActive })
    emit('changed')
    membersStore.fetchMembers().catch(() => {})
    toast.success(`${u.display_name} ${nextActive ? 'enabled' : 'disabled'}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update account status'))
  } finally {
    togglingStatusId.value = null
  }
}

async function deleteAccount(u: ServerUser) {
  const confirmed = window.confirm(
    `Permanently delete "${u.display_name}" across ALL groups? Their ratings, reviews, watched statuses, skips, and notifications will be removed everywhere. This cannot be undone.`
  )
  if (!confirmed) return

  deletingId.value = u.id
  try {
    await api.delete(`/admin/users/${u.id}`)
    emit('changed')
    membersStore.fetchMembers().catch(() => {})
    toast.success(`Deleted "${u.display_name}"`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to delete account'))
  } finally {
    deletingId.value = null
  }
}

async function generateResetLink(u: ServerUser) {
  resettingId.value = u.id
  try {
    const { data } = await api.post<{ token: string; reset_url: string; expires_at: string; email_sent?: boolean }>(
      `/admin/users/${u.id}/reset-password`
    )
    resetLinkModal.value = {
      memberName: u.display_name,
      url: data.reset_url,
      expiresAt: data.expires_at,
    }
    const msg = data.email_sent
      ? `Reset link created, emailed & copied for ${u.display_name}!`
      : `Reset link created & copied for ${u.display_name}!`
    await copyLink(data.reset_url, msg)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to generate reset link'))
  } finally {
    resettingId.value = null
  }
}

async function copyLink(url: string, successMsg: string) {
  try {
    await navigator.clipboard.writeText(url)
    toast.success(successMsg)
  } catch {
    toast.info(url)
  }
}
</script>
