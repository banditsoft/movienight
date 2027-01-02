<template>
  <div class="space-y-8">
    <div>
      <h1 class="text-3xl font-bold tracking-tight text-white">Members</h1>
      <p class="text-slate-300 mt-1 text-[15px]">
        {{ membersStore.activeMembers.length }} active member{{ membersStore.activeMembers.length === 1 ? '' : 's' }}
        <template v-if="groupsStore.activeGroup"> in {{ groupsStore.activeGroup.name }}</template>
        · {{ membersStore.onlineCount }} online now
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
            <div class="flex flex-wrap items-center gap-1.5">
              <h2 class="font-semibold text-white truncate">{{ member.display_name }}</h2>
              <span
                v-if="member.is_admin"
                class="px-1.5 py-0.5 rounded bg-brand-500/20 text-brand-400 text-[10px] font-semibold uppercase"
              >
                Server Admin
              </span>
              <span
                v-else-if="member.is_group_admin"
                class="px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-300 text-[10px] font-semibold uppercase"
              >
                Group Admin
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

    <!-- Group Admin / Server Admin: Manage Group Membership -->
    <section
      v-if="groupsStore.isGroupAdmin && groupsStore.activeGroup"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5"
    >
      <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
        <div>
          <h2 class="text-xl font-bold text-white">Manage Group Members</h2>
          <p class="text-xs text-slate-400 mt-0.5">
            Manage group admin roles and membership in <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>.
            Removing someone here only removes them from this group without deleting their account.
          </p>
        </div>
        <router-link
          v-if="auth.isAdmin"
          to="/settings?section=admin-users"
          class="text-xs text-brand-500 hover:underline shrink-0"
        >
          Manage all server accounts →
        </router-link>
      </div>

      <!-- Server Admin quick-add existing server user -->
      <form
        v-if="auth.isAdmin && availableUsersToAdd.length > 0"
        class="flex flex-col sm:flex-row sm:items-center gap-2.5 rounded-xl bg-navy-900/70 border border-navy-700/70 p-3.5"
        @submit.prevent="addExistingUser"
      >
        <select
          v-model="selectedUserIdToAdd"
          class="flex-1 rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        >
          <option :value="null" disabled>Add an existing server user to {{ groupsStore.activeGroup.name }}…</option>
          <option v-for="u in availableUsersToAdd" :key="u.id" :value="u.id">
            {{ u.display_name }} ({{ u.email }}){{ u.is_active ? '' : ' [Disabled]' }}
          </option>
        </select>
        <label class="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer shrink-0">
          <input
            v-model="addAsGroupAdmin"
            type="checkbox"
            class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500"
          />
          Group Admin
        </label>
        <button
          type="submit"
          :disabled="addingUser || !selectedUserIdToAdd"
          class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold disabled:opacity-50 whitespace-nowrap"
        >
          {{ addingUser ? 'Adding...' : 'Add to Group' }}
        </button>
      </form>

      <div class="overflow-x-auto rounded-xl border border-navy-700/70">
        <table class="w-full text-left text-sm">
          <thead class="bg-navy-800/70 text-xs text-slate-300">
            <tr>
              <th class="px-4 py-2.5">Member</th>
              <th class="px-4 py-2.5">Group Role</th>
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
                  class="px-2 py-0.5 rounded-full bg-brand-500/15 text-brand-400 text-xs font-medium"
                >
                  Server Admin
                </span>
                <span
                  v-else-if="member.is_group_admin"
                  class="px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 text-xs font-medium"
                >
                  Group Admin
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
                  v-if="!member.is_admin && (member.id !== auth.user?.id || auth.isAdmin)"
                  type="button"
                  :disabled="togglingRoleMemberId === member.id"
                  class="text-xs font-medium hover:underline disabled:opacity-50"
                  :class="member.is_group_admin ? 'text-amber-300' : 'text-indigo-300'"
                  @click="toggleGroupAdmin(member)"
                >
                  {{ member.is_group_admin ? 'Remove Group Admin' : 'Make Group Admin' }}
                </button>
                <button
                  v-if="(member.id !== auth.user?.id || auth.isAdmin) && (!member.is_admin || auth.isAdmin)"
                  type="button"
                  :disabled="removingMemberId === member.id"
                  class="text-xs font-medium text-rose-400 hover:text-rose-300 hover:underline disabled:opacity-50"
                  @click="removeFromGroup(member)"
                >
                  {{ removingMemberId === member.id ? 'Removing...' : 'Remove from Group' }}
                </button>
                <span v-if="member.id === auth.user?.id && !auth.isAdmin" class="text-xs text-slate-500">(you)</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Group Admin / Server Admin: Invite Management -->
    <section
      v-if="groupsStore.isGroupAdmin && groupsStore.activeGroup"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5"
    >
      <div>
        <h2 class="text-xl font-bold text-white">Invite to {{ groupsStore.activeGroup.name }}</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Generate single-use invitation links for new or existing users to join this group.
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
                <div class="flex flex-wrap items-center gap-1.5">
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

                  <span
                    v-if="inv.email_sent"
                    :title="inv.email_sent_at ? `Emailed ${formatDate(inv.email_sent_at)}` : 'Email sent'"
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-400 text-xs font-medium"
                  >
                    <MailCheck class="h-3 w-3" />
                    Emailed
                  </span>
                  <span
                    v-else-if="inv.email && !inv.is_used && !inv.is_expired"
                    title="Invite email was not sent — copy the link or send it once SMTP is configured"
                    class="px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 text-xs font-medium"
                  >
                    Not emailed
                  </span>
                </div>
              </td>
              <td class="px-4 py-3 text-xs text-slate-400">{{ formatDate(inv.expires_at) }}</td>
              <td class="px-4 py-3 text-right space-x-2.5 whitespace-nowrap">
                <button
                  v-if="!inv.is_used && !inv.is_expired && inv.email && configStore.emailEnabled"
                  type="button"
                  :disabled="resendingInviteId === inv.id"
                  class="text-xs text-sky-400 hover:underline font-medium disabled:opacity-50"
                  @click="resendInvite(inv)"
                >
                  {{ resendingInviteId === inv.id ? 'Sending...' : inv.email_sent ? 'Resend' : 'Send Email' }}
                </button>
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
      <p v-else class="text-sm text-slate-400">No invites created for this group yet.</p>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { MailCheck } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import { useGroupsStore } from '@/stores/groups'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { Invite, Member, ServerUser } from '@/types'
import { formatDate } from '@/utils/formatDate'

const auth = useAuthStore()
const configStore = useConfigStore()
const groupsStore = useGroupsStore()
const membersStore = useMembersStore()
const toast = useToastStore()

const invites = ref<Invite[]>([])
const inviteDisplayName = ref('')
const inviteEmail = ref('')
const creatingInvite = ref(false)
const resendingInviteId = ref<number | null>(null)
const togglingRoleMemberId = ref<number | null>(null)
const removingMemberId = ref<number | null>(null)

const allServerUsers = ref<ServerUser[]>([])
const selectedUserIdToAdd = ref<number | null>(null)
const addAsGroupAdmin = ref(false)
const addingUser = ref(false)

const availableUsersToAdd = computed(() => {
  const existingIds = new Set(membersStore.members.map((m) => m.id))
  return allServerUsers.value.filter((u) => !existingIds.has(u.id))
})

async function loadServerUsers() {
  if (!auth.isAdmin) return
  try {
    const { data } = await api.get<ServerUser[]>('/admin/users')
    allServerUsers.value = data
  } catch {
    // Non-fatal
  }
}

async function addExistingUser() {
  const gid = groupsStore.activeGroupId
  if (!gid || !selectedUserIdToAdd.value) return
  addingUser.value = true
  try {
    await api.post(`/groups/${gid}/members`, {
      user_id: selectedUserIdToAdd.value,
      is_admin: addAsGroupAdmin.value,
    })
    selectedUserIdToAdd.value = null
    addAsGroupAdmin.value = false
    await Promise.all([membersStore.fetchMembers(), loadServerUsers(), groupsStore.fetchGroups(gid)])
    toast.success('Added member to group')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to add user to group'))
  } finally {
    addingUser.value = false
  }
}

async function toggleGroupAdmin(member: Member) {
  const gid = groupsStore.activeGroupId
  if (!gid) return
  const nextAdmin = !member.is_group_admin
  const prompt = nextAdmin
    ? `Give "${member.display_name}" Group Admin access in "${groupsStore.activeGroup?.name}"?`
    : `Remove Group Admin access from "${member.display_name}" in "${groupsStore.activeGroup?.name}"?`
  if (!window.confirm(prompt)) return

  togglingRoleMemberId.value = member.id
  try {
    await api.put(`/groups/${gid}/members/${member.id}/role`, { is_admin: nextAdmin })
    member.is_group_admin = nextAdmin
    toast.success(`${member.display_name} is now ${nextAdmin ? 'a Group Admin' : 'a regular member'}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update group role'))
  } finally {
    togglingRoleMemberId.value = null
  }
}

async function removeFromGroup(member: Member) {
  const gid = groupsStore.activeGroupId
  if (!gid) return
  const confirmed = window.confirm(
    `Remove "${member.display_name}" from "${groupsStore.activeGroup?.name}"? Their account and other groups will remain untouched.`
  )
  if (!confirmed) return

  removingMemberId.value = member.id
  try {
    await api.delete(`/groups/${gid}/members/${member.id}`)
    membersStore.members = membersStore.members.filter((m) => m.id !== member.id)
    await groupsStore.fetchGroups()
    await loadServerUsers()
    toast.success(`Removed "${member.display_name}" from group`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to remove member from group'))
  } finally {
    removingMemberId.value = null
  }
}

async function loadInvites() {
  if (!groupsStore.isGroupAdmin || !groupsStore.activeGroupId) {
    invites.value = []
    return
  }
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

async function resendInvite(inv: Invite) {
  resendingInviteId.value = inv.id
  try {
    const { data } = await api.post<Invite>(`/invites/${inv.id}/resend`)
    invites.value = invites.value.map((item) => (item.id === data.id ? data : item))
    toast.success(`Invite email sent to ${data.email}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to send invite email'))
  } finally {
    resendingInviteId.value = null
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

async function loadAll() {
  await membersStore.fetchMembers().catch(() => {})
  await Promise.all([loadInvites(), loadServerUsers()])
}

watch(
  () => groupsStore.activeGroupId,
  (nextId, prevId) => {
    if (nextId && nextId !== prevId) {
      selectedUserIdToAdd.value = null
      void loadAll()
    }
  }
)

onMounted(() => {
  void loadAll()
})
</script>
