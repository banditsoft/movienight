<template>
  <div class="space-y-8">
    <div>
      <h1 class="text-3xl font-bold tracking-tight text-white">Members</h1>
      <p class="text-slate-300 mt-1 text-[15px]">
        {{ membersStore.activeMembers.length }} active club members · {{ membersStore.onlineCount }} online now
      </p>
    </div>

    <!-- Members Grid -->
    <div v-if="membersStore.loading && membersStore.members.length === 0" class="py-12 flex justify-center">
      <div class="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <router-link
        v-for="member in membersStore.members"
        :key="member.id"
        :to="`/members/${member.id}`"
        class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 hover:border-brand-500/60 transition-colors block"
        :class="{ 'opacity-60': !member.is_active }"
      >
        <div class="flex items-center gap-3.5 mb-4">
          <div class="relative">
            <UserAvatar :name="member.display_name" :color="member.avatar_color" size="md" />
            <span
              v-if="member.is_active && member.is_online"
              class="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full bg-emerald-400 ring-2 ring-navy-850"
            />
          </div>
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <h2 class="font-semibold text-white truncate">{{ member.display_name }}</h2>
              <span
                v-if="member.is_admin"
                class="px-1.5 py-0.5 rounded bg-brand-500/20 text-brand-500 text-[10px] font-semibold uppercase"
              >
                Admin
              </span>
              <span
                v-if="!member.is_active"
                class="px-1.5 py-0.5 rounded bg-rose-500/15 text-rose-300 text-[10px] font-semibold uppercase"
              >
                Disabled
              </span>
            </div>
            <p v-if="member.email" class="text-xs text-slate-400 truncate">{{ member.email }}</p>
            <p v-else class="text-xs text-slate-500">{{ member.is_online ? 'Online' : 'Member' }}</p>
          </div>
        </div>

        <div class="grid grid-cols-3 gap-2 text-center">
          <div class="rounded-xl bg-navy-900 py-2.5 px-1">
            <div class="text-lg font-bold text-white">{{ member.movies_added }}</div>
            <div class="text-[11px] text-slate-400">Added</div>
          </div>
          <div class="rounded-xl bg-navy-900 py-2.5 px-1">
            <div class="text-lg font-bold text-emerald-400">{{ member.movies_watched }}</div>
            <div class="text-[11px] text-slate-400">Watched</div>
          </div>
          <div class="rounded-xl bg-navy-900 py-2.5 px-1">
            <div class="text-lg font-bold text-amber-400">{{ member.ratings_count }}</div>
            <div class="text-[11px] text-slate-400">Rated</div>
          </div>
        </div>
      </router-link>
    </div>

    <!-- Admin User Management -->
    <section v-if="auth.isAdmin" class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-xl font-bold text-white">Manage Members</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Enable, disable, or permanently delete member accounts, manage admin access, and generate password reset links.
        </p>
      </div>

      <div class="overflow-x-auto rounded-xl border border-navy-700/70">
        <table class="w-full text-left text-sm">
          <thead class="bg-navy-800/70 text-xs text-slate-300">
            <tr>
              <th class="px-4 py-2.5">Member</th>
              <th class="px-4 py-2.5">Role</th>
              <th class="px-4 py-2.5">Status</th>
              <th class="px-4 py-2.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="member in membersStore.members"
              :key="`manage-${member.id}`"
              class="border-t border-navy-700/60 bg-navy-900/50"
            >
              <td class="px-4 py-3">
                <div class="font-medium text-white">{{ member.display_name }}</div>
                <div v-if="member.email" class="text-xs text-slate-400">{{ member.email }}</div>
              </td>
              <td class="px-4 py-3">
                <span
                  v-if="member.is_admin"
                  class="px-2 py-0.5 rounded-full bg-brand-500/15 text-brand-500 text-xs font-medium"
                >
                  Admin
                </span>
                <span
                  v-else
                  class="px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-300 text-xs font-medium"
                >
                  Member
                </span>
              </td>
              <td class="px-4 py-3">
                <span
                  v-if="member.is_active"
                  class="px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 text-xs font-medium"
                >
                  Active
                </span>
                <span
                  v-else
                  class="px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-300 text-xs font-medium"
                >
                  Disabled
                </span>
              </td>
              <td class="px-4 py-3 text-right space-x-3 whitespace-nowrap">
                <button
                  type="button"
                  class="text-xs text-slate-200 hover:text-white hover:underline font-medium"
                  @click="openEditMember(member)"
                >
                  Edit
                </button>
                <button
                  v-if="member.id !== auth.user?.id"
                  type="button"
                  :disabled="togglingRoleMemberId === member.id"
                  class="text-xs font-medium hover:underline disabled:opacity-50"
                  :class="member.is_admin ? 'text-amber-300' : 'text-indigo-300'"
                  @click="toggleMemberRole(member)"
                >
                  {{ member.is_admin ? 'Remove Admin' : 'Make Admin' }}
                </button>
                <button
                  type="button"
                  :disabled="resettingMemberId === member.id"
                  class="text-xs text-brand-500 hover:underline font-medium disabled:opacity-50"
                  @click="generateResetLink(member)"
                >
                  {{ resettingMemberId === member.id ? 'Generating...' : 'Reset Link' }}
                </button>
                <button
                  v-if="member.id !== auth.user?.id"
                  type="button"
                  :disabled="togglingMemberId === member.id || deletingMemberId === member.id"
                  class="text-xs font-medium hover:underline disabled:opacity-50"
                  :class="member.is_active ? 'text-rose-400' : 'text-emerald-400'"
                  @click="toggleMemberStatus(member)"
                >
                  {{ member.is_active ? 'Disable' : 'Enable' }}
                </button>
                <button
                  v-if="member.id !== auth.user?.id"
                  type="button"
                  :disabled="deletingMemberId === member.id || togglingMemberId === member.id"
                  class="text-xs font-medium text-red-400 hover:text-red-300 hover:underline disabled:opacity-50"
                  @click="deleteMember(member)"
                >
                  {{ deletingMemberId === member.id ? 'Deleting...' : 'Delete' }}
                </button>
                <span v-else class="text-xs text-slate-500">(you)</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Admin Invite Management -->
    <section v-if="auth.isAdmin" class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-xl font-bold text-white">Invite Members</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Generate single-use invitation links for friends to join the club.
        </p>
      </div>

      <form class="flex flex-col sm:flex-row gap-2.5 max-w-2xl" @submit.prevent="createInvite">
        <input
          v-model="inviteDisplayName"
          required
          type="text"
          placeholder="Display name (e.g. Alex)"
          class="flex-1 rounded-xl bg-navy-900 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <input
          v-model="inviteEmail"
          type="email"
          placeholder="Email (optional)"
          class="flex-1 rounded-xl bg-navy-900 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          type="submit"
          :disabled="creatingInvite || !inviteDisplayName.trim()"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50 whitespace-nowrap"
        >
          {{ creatingInvite ? 'Creating...' : 'Generate Invite' }}
        </button>
      </form>

      <div v-if="invites.length > 0" class="overflow-x-auto rounded-xl border border-navy-700/70">
        <table class="w-full text-left text-sm">
          <thead class="bg-navy-800/70 text-xs text-slate-300">
            <tr>
              <th class="px-4 py-2.5">Name</th>
              <th class="px-4 py-2.5">Email</th>
              <th class="px-4 py-2.5">Status</th>
              <th class="px-4 py-2.5">Expires</th>
              <th class="px-4 py-2.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="inv in invites"
              :key="inv.id"
              class="border-t border-navy-700/60 bg-navy-900/50"
            >
              <td class="px-4 py-3 text-white font-medium">{{ inv.display_name || '—' }}</td>
              <td class="px-4 py-3 text-slate-300">{{ inv.email || '—' }}</td>
              <td class="px-4 py-3">
                <span
                  v-if="inv.is_used"
                  class="px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 text-xs font-medium"
                >
                  Used
                </span>
                <span
                  v-else-if="inv.is_expired"
                  class="px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-400 text-xs font-medium"
                >
                  Expired
                </span>
                <span
                  v-else
                  class="px-2 py-0.5 rounded-full bg-brand-500/15 text-brand-500 text-xs font-medium"
                >
                  Pending
                </span>
              </td>
              <td class="px-4 py-3 text-xs text-slate-400">{{ formatDate(inv.expires_at) }}</td>
              <td class="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                <button
                  v-if="!inv.is_used && !inv.is_expired"
                  type="button"
                  class="text-xs text-brand-500 hover:underline font-medium"
                  @click="copyLink(inv.invite_url)"
                >
                  Copy Link
                </button>
                <button
                  type="button"
                  class="text-xs text-rose-400 hover:underline"
                  @click="revokeInvite(inv.id)"
                >
                  Delete
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="text-sm text-slate-400">No invites created yet.</p>
    </section>

    <!-- Edit Member Modal -->
    <div
      v-if="editingMember"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
      @click.self="closeEditMember"
    >
      <form
        class="w-full max-w-md rounded-2xl bg-navy-900 border border-navy-700/80 p-6 shadow-2xl space-y-4"
        @submit.prevent="saveEditMember"
      >
        <div>
          <h3 class="text-lg font-bold text-white">Edit Member</h3>
          <p class="text-xs text-slate-400 mt-1">
            Update display name or email address for <strong class="text-slate-200">{{ editingMember.display_name }}</strong>.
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
              class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Email Address *</label>
            <input
              v-model="editForm.email"
              required
              maxlength="255"
              type="email"
              class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div class="flex justify-end gap-2 pt-1">
          <button
            type="button"
            class="px-4 py-2 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-navy-800"
            @click="closeEditMember"
          >
            Cancel
          </button>
          <button
            type="submit"
            :disabled="savingEditMember || !editForm.display_name.trim() || !editForm.email.trim()"
            class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          >
            {{ savingEditMember ? 'Saving...' : 'Save Changes' }}
          </button>
        </div>
      </form>
    </div>

    <!-- Reset Link Modal -->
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
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { Invite, Member, User } from '@/types'
import { formatDate } from '@/utils/formatDate'

const auth = useAuthStore()
const membersStore = useMembersStore()
const toast = useToastStore()

const invites = ref<Invite[]>([])
const inviteDisplayName = ref('')
const inviteEmail = ref('')
const creatingInvite = ref(false)
const togglingMemberId = ref<number | null>(null)
const deletingMemberId = ref<number | null>(null)
const togglingRoleMemberId = ref<number | null>(null)
const resettingMemberId = ref<number | null>(null)
const resetLinkModal = ref<{ memberName: string; url: string; expiresAt: string } | null>(null)
const editingMember = ref<Member | null>(null)
const editForm = reactive({ display_name: '', email: '' })
const savingEditMember = ref(false)

function openEditMember(member: Member) {
  editingMember.value = member
  editForm.display_name = member.display_name
  editForm.email = member.email || ''
}

function closeEditMember() {
  editingMember.value = null
}

async function saveEditMember() {
  if (!editingMember.value) return
  savingEditMember.value = true
  try {
    const { data } = await api.put<User>(`/members/${editingMember.value.id}`, {
      display_name: editForm.display_name.trim(),
      email: editForm.email.trim(),
    })
    editingMember.value.display_name = data.display_name
    editingMember.value.email = data.email
    if (auth.user && data.id === auth.user.id) {
      auth.updateLocalUser(data)
    }
    toast.success(`Updated "${data.display_name}"`)
    closeEditMember()
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update member'))
  } finally {
    savingEditMember.value = false
  }
}

async function toggleMemberRole(member: Member) {
  const nextAdmin = !member.is_admin
  const prompt = nextAdmin
    ? `Give "${member.display_name}" admin access?`
    : `Remove admin access from "${member.display_name}"?`
  if (!window.confirm(prompt)) {
    return
  }
  togglingRoleMemberId.value = member.id
  try {
    await api.put(`/members/${member.id}/role`, { is_admin: nextAdmin })
    member.is_admin = nextAdmin
    toast.success(`${member.display_name} is now ${nextAdmin ? 'an admin' : 'a regular member'}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update member role'))
  } finally {
    togglingRoleMemberId.value = null
  }
}

async function toggleMemberStatus(member: Member) {
  const nextActive = !member.is_active
  const action = nextActive ? 'Enable' : 'Disable'
  if (!nextActive && !window.confirm(`Disable "${member.display_name}"? They will not be able to sign in until re-enabled.`)) {
    return
  }
  togglingMemberId.value = member.id
  try {
    await api.put(`/members/${member.id}/status`, { is_active: nextActive })
    member.is_active = nextActive
    if (!nextActive) member.is_online = false
    toast.success(`${member.display_name} ${nextActive ? 'enabled' : 'disabled'}`)
  } catch (err) {
    toast.error(extractApiError(err, `Failed to ${action.toLowerCase()} member`))
  } finally {
    togglingMemberId.value = null
  }
}

async function deleteMember(member: Member) {
  const confirmed = window.confirm(
    `Permanently delete "${member.display_name}"? Their ratings, reviews, watched statuses, skips, and notifications will be removed, and any movies or invites they created will show "Deleted User". This cannot be undone.`
  )
  if (!confirmed) {
    return
  }
  deletingMemberId.value = member.id
  try {
    await api.delete(`/members/${member.id}`)
    membersStore.members = membersStore.members.filter((m) => m.id !== member.id)
    await loadInvites()
    toast.success(`Deleted "${member.display_name}"`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to delete member'))
  } finally {
    deletingMemberId.value = null
  }
}

async function generateResetLink(member: Member) {
  resettingMemberId.value = member.id
  try {
    const { data } = await api.post<{ token: string; reset_url: string; expires_at: string; email_sent?: boolean }>(
      `/members/${member.id}/reset-password`
    )
    resetLinkModal.value = {
      memberName: member.display_name,
      url: data.reset_url,
      expiresAt: data.expires_at,
    }
    const msg = data.email_sent
      ? `Reset link created, emailed & copied for ${member.display_name}!`
      : `Reset link created & copied for ${member.display_name}!`
    await copyLink(data.reset_url, msg)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to generate reset link'))
  } finally {
    resettingMemberId.value = null
  }
}

async function loadInvites() {
  if (!auth.isAdmin) return
  try {
    const { data } = await api.get<Invite[]>('/invites')
    invites.value = data
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to load invites'))
  }
}

async function createInvite() {
  if (!inviteDisplayName.value.trim()) return
  creatingInvite.value = true
  try {
    const payload: { display_name: string; email?: string } = {
      display_name: inviteDisplayName.value.trim(),
    }
    if (inviteEmail.value.trim()) {
      payload.email = inviteEmail.value.trim()
    }
    const { data } = await api.post<Invite>('/invites', payload)
    invites.value.unshift(data)
    inviteDisplayName.value = ''
    inviteEmail.value = ''
    const msg = data.email_sent
      ? 'Invite created, emailed & link copied!'
      : 'Invite created & link copied!'
    await copyLink(data.invite_url, msg)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to create invite'))
  } finally {
    creatingInvite.value = false
  }
}

async function revokeInvite(id: number) {
  try {
    await api.delete(`/invites/${id}`)
    invites.value = invites.value.filter((i) => i.id !== id)
    toast.info('Invite removed')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to delete invite'))
  }
}

async function copyLink(url: string, successMsg = 'Invite link copied!') {
  try {
    await navigator.clipboard.writeText(url)
    toast.success(successMsg)
  } catch {
    toast.info(url)
  }
}

onMounted(() => {
  membersStore.fetchMembers().catch(() => {})
  loadInvites()
})
</script>
