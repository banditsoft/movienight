<template>
  <div class="max-w-xl mx-auto py-8 space-y-6">
    <div class="rounded-2xl bg-navy-850 border border-navy-700/80 p-8 text-center space-y-4">
      <span class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-500/15 text-brand-400">
        <Film class="h-7 w-7" />
      </span>
      <div>
        <h1 class="text-2xl font-bold text-white">No Movie Groups Yet</h1>
        <p class="text-sm text-slate-400 mt-1.5">
          <template v-if="auth.isAdmin">
            Create a movie group below to start adding movies and members, or accept an invite link.
          </template>
          <template v-else>
            You aren't a member of any movie groups right now. Ask a group admin for an invite link or paste an invite token below.
          </template>
        </p>
      </div>
    </div>

    <!-- Server Admin: Create Movie Group directly -->
    <section
      v-if="auth.isAdmin"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Create a Movie Group</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Spin up a new club (e.g. Friends or Family). You can add existing users or send invite links right after.
        </p>
      </div>

      <form class="space-y-3" @submit.prevent="handleCreateGroup">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Name *</label>
          <input
            v-model="newGroupName"
            required
            maxlength="100"
            type="text"
            placeholder="e.g. Friends or Family"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie List Heading (optional)</label>
          <input
            v-model="newGroupHeading"
            maxlength="100"
            type="text"
            placeholder="Shared Movie List"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <button
          type="submit"
          :disabled="creatingGroup || !newGroupName.trim()"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          <Plus class="h-4 w-4" />
          {{ creatingGroup ? 'Creating...' : 'Create Group' }}
        </button>
      </form>
    </section>

    <!-- Join via Invite Token -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
      <div>
        <h2 class="text-lg font-bold text-white">Join with an Invite Token</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Paste an invitation token or link you received from a group admin.
        </p>
      </div>

      <form class="flex flex-col sm:flex-row gap-2.5" @submit.prevent="handleAcceptInvite">
        <input
          v-model="inviteInput"
          required
          type="text"
          placeholder="Paste invite token or invite URL"
          class="flex-1 rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          type="submit"
          :disabled="accepting || !inviteInput.trim()"
          class="px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold disabled:opacity-50 whitespace-nowrap"
        >
          {{ accepting ? 'Joining...' : 'Join Group' }}
        </button>
      </form>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Film, Plus } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'
import type { InviteAcceptResponse } from '@/types'

const auth = useAuthStore()
const groupsStore = useGroupsStore()
const toast = useToastStore()
const router = useRouter()

const newGroupName = ref('')
const newGroupHeading = ref('')
const creatingGroup = ref(false)

const inviteInput = ref('')
const accepting = ref(false)

function extractToken(raw: string): string {
  const trimmed = raw.trim()
  try {
    const parsed = new URL(trimmed)
    const tokenParam = parsed.searchParams.get('token')
    if (tokenParam) return tokenParam.trim()
  } catch {
    // Plain token string
  }
  return trimmed
}

async function handleCreateGroup() {
  if (!newGroupName.value.trim()) return
  creatingGroup.value = true
  try {
    const grp = await groupsStore.createGroup({
      name: newGroupName.value.trim(),
      movie_list_heading: newGroupHeading.value.trim() || undefined,
      include_self: true,
    })
    toast.success(`Created "${grp.name}"`)
    await router.replace('/movies')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to create group'))
  } finally {
    creatingGroup.value = false
  }
}

async function handleAcceptInvite() {
  const token = extractToken(inviteInput.value)
  if (!token) return
  accepting.value = true
  try {
    const { data } = await api.post<InviteAcceptResponse>('/invites/accept', { token })
    await groupsStore.fetchGroups(data.group.id)
    toast.success(`Joined "${data.group.name}"!`)
    await router.replace('/movies')
  } catch (err) {
    toast.error(extractApiError(err, 'Could not accept invitation'))
  } finally {
    accepting.value = false
  }
}
</script>
