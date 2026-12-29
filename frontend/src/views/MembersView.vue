<template>
  <div class="space-y-8">
    <div>
      <h1 class="text-3xl font-bold tracking-tight text-white">Members</h1>
      <p class="text-slate-300 mt-1 text-[15px]">
        {{ membersStore.members.length }} club members · {{ membersStore.onlineCount }} online now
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
      >
        <div class="flex items-center gap-3.5 mb-4">
          <div class="relative">
            <UserAvatar :name="member.display_name" :color="member.avatar_color" size="md" />
            <span
              v-if="member.is_online"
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

    <!-- Admin Invite Management -->
    <section v-if="auth.isAdmin" class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-xl font-bold text-white">Invite Members</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Generate single-use invitation links for friends to join the club.
        </p>
      </div>

      <form class="flex flex-col sm:flex-row gap-2.5 max-w-xl" @submit.prevent="createInvite">
        <input
          v-model="inviteEmail"
          required
          type="email"
          placeholder="friend@example.com"
          class="flex-1 rounded-xl bg-navy-900 border border-navy-700 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          type="submit"
          :disabled="creatingInvite"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ creatingInvite ? 'Creating...' : 'Generate Invite' }}
        </button>
      </form>

      <div v-if="invites.length > 0" class="overflow-x-auto rounded-xl border border-navy-700/70">
        <table class="w-full text-left text-sm">
          <thead class="bg-navy-800/70 text-xs text-slate-300">
            <tr>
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
              <td class="px-4 py-3 text-white">{{ inv.email }}</td>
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
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { useToastStore } from '@/stores/toast'
import type { Invite } from '@/types'
import { formatDate } from '@/utils/formatDate'

const auth = useAuthStore()
const membersStore = useMembersStore()
const toast = useToastStore()

const invites = ref<Invite[]>([])
const inviteEmail = ref('')
const creatingInvite = ref(false)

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
  if (!inviteEmail.value.trim()) return
  creatingInvite.value = true
  try {
    const { data } = await api.post<Invite>('/invites', { email: inviteEmail.value.trim() })
    invites.value.unshift(data)
    inviteEmail.value = ''
    await copyLink(data.invite_url, 'Invite created & link copied!')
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
