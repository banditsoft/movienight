<template>
  <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
    <div>
      <h2 class="text-lg font-bold text-white">Movie Groups</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Create isolated movie clubs (e.g. Friends, Family) on this server, or delete a group to clear its data while keeping user accounts intact.
      </p>
    </div>

    <!-- Create Group Form -->
    <form class="rounded-xl bg-navy-900/70 border border-navy-700/70 p-4 space-y-3.5" @submit.prevent="handleCreateGroup">
      <div class="text-xs font-semibold uppercase tracking-wider text-slate-400">Create New Group</div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1">Group Name *</label>
          <input
            v-model="createForm.name"
            required
            maxlength="100"
            type="text"
            placeholder="e.g. Family Movie Night"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1">Movie List Heading</label>
          <input
            v-model="createForm.movie_list_heading"
            maxlength="100"
            type="text"
            placeholder="Shared Movie List"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-4">
        <label class="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
          <input
            v-model="createForm.include_self"
            type="checkbox"
            class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500"
          />
          Add me to this group
        </label>
      </div>

      <div v-if="otherUsers.length > 0" class="space-y-1.5">
        <div class="text-xs font-medium text-slate-300">Add existing users (optional)</div>
        <div class="flex flex-wrap gap-2">
          <label
            v-for="u in otherUsers"
            :key="u.id"
            class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs cursor-pointer transition-colors"
            :class="selectedMemberIds.includes(u.id)
              ? 'bg-brand-500/20 border-brand-500/50 text-white'
              : 'bg-navy-900 border-navy-700 text-slate-300 hover:bg-navy-800'"
          >
            <input
              v-model="selectedMemberIds"
              type="checkbox"
              :value="u.id"
              class="sr-only"
            />
            <span>{{ u.display_name }}</span>
          </label>
        </div>
      </div>

      <button
        type="submit"
        :disabled="creating || !createForm.name.trim()"
        class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold disabled:opacity-50"
      >
        <Plus class="h-3.5 w-3.5" />
        {{ creating ? 'Creating...' : 'Create Group' }}
      </button>
    </form>

    <!-- Existing Groups List -->
    <div v-if="loading && allGroups.length === 0" class="py-6 flex justify-center">
      <div class="h-6 w-6 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <div v-else-if="allGroups.length > 0" class="overflow-x-auto rounded-xl border border-navy-700/70">
      <table class="w-full text-left text-sm">
        <thead class="bg-navy-800/70 text-xs text-slate-300">
          <tr>
            <th class="px-4 py-2.5">Group</th>
            <th class="px-4 py-2.5">Members</th>
            <th class="px-4 py-2.5">Movies</th>
            <th class="px-4 py-2.5 text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="grp in allGroups"
            :key="grp.id"
            class="border-t border-navy-700/60 bg-navy-900/50"
          >
            <td class="px-4 py-3">
              <div class="flex items-center gap-2">
                <span class="font-medium text-white">{{ grp.name }}</span>
                <span
                  v-if="grp.id === groupsStore.activeGroupId"
                  class="px-1.5 py-0.5 rounded bg-brand-500/20 text-brand-400 text-[10px] font-semibold uppercase"
                >
                  Active
                </span>
              </div>
              <div class="text-xs text-slate-400">{{ grp.movie_list_heading }}</div>
            </td>
            <td class="px-4 py-3 text-slate-300">{{ grp.member_count }}</td>
            <td class="px-4 py-3 text-slate-300">{{ grp.movie_count }}</td>
            <td class="px-4 py-3 text-right space-x-3 whitespace-nowrap">
              <button
                v-if="grp.is_member && grp.id !== groupsStore.activeGroupId"
                type="button"
                class="text-xs text-brand-400 hover:underline font-medium"
                @click="switchTo(grp)"
              >
                Switch
              </button>
              <button
                v-if="!grp.is_member"
                type="button"
                :disabled="joiningGroupId === grp.id"
                class="text-xs text-emerald-400 hover:underline font-medium disabled:opacity-50"
                @click="joinGroupAsAdmin(grp)"
              >
                {{ joiningGroupId === grp.id ? 'Joining...' : 'Join' }}
              </button>
              <button
                type="button"
                class="text-xs text-rose-400 hover:text-rose-300 hover:underline font-medium"
                @click="openDeleteModal(grp)"
              >
                Delete
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="text-sm text-slate-400">No movie groups exist on this server yet. Create one above.</p>

    <!-- Type-to-Confirm Delete Group Modal -->
    <div
      v-if="deletingGroup"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
      @click.self="closeDeleteModal"
    >
      <form
        class="w-full max-w-md rounded-2xl bg-navy-900 border border-rose-500/40 p-6 shadow-2xl space-y-4"
        @submit.prevent="confirmDeleteGroup"
      >
        <div class="flex items-start gap-3">
          <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-500/15 text-rose-400">
            <AlertTriangle class="h-5 w-5" />
          </span>
          <div>
            <h3 class="text-lg font-bold text-white">Delete "{{ deletingGroup.name }}"?</h3>
            <p class="text-xs text-slate-300 mt-1 leading-relaxed">
              This will permanently delete
              <strong class="text-white">{{ deletingGroup.movie_count }} movie{{ deletingGroup.movie_count === 1 ? '' : 's' }}</strong>,
              all ratings, reviews, watch history, invites, and picker history in this group, and remove
              <strong class="text-white">{{ deletingGroup.member_count }} member{{ deletingGroup.member_count === 1 ? '' : 's' }}</strong>
              from it.
            </p>
            <p class="text-xs text-emerald-300/90 mt-2">
              User accounts and other movie groups will NOT be deleted.
            </p>
          </div>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Type <strong class="text-white select-all">{{ deletingGroup.name }}</strong> to confirm
          </label>
          <input
            v-model="deleteConfirmInput"
            type="text"
            autocomplete="off"
            :placeholder="deletingGroup.name"
            class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-rose-500"
          />
        </div>

        <div class="flex justify-end gap-2 pt-1">
          <button
            type="button"
            class="px-4 py-2 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-navy-800"
            @click="closeDeleteModal"
          >
            Cancel
          </button>
          <button
            type="submit"
            :disabled="deletingBusy || deleteConfirmInput.trim() !== deletingGroup.name"
            class="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-sm font-semibold disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {{ deletingBusy ? 'Deleting...' : 'Permanently Delete Group' }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { AlertTriangle, Plus } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'
import type { GroupSummary, ServerUser } from '@/types'

const props = defineProps<{
  serverUsers: ServerUser[]
}>()

const emit = defineEmits<{
  (e: 'changed'): void
}>()

const auth = useAuthStore()
const groupsStore = useGroupsStore()
const toast = useToastStore()

const allGroups = ref<GroupSummary[]>([])
const loading = ref(false)
const creating = ref(false)
const joiningGroupId = ref<number | null>(null)

const createForm = reactive({
  name: '',
  movie_list_heading: '',
  include_self: true,
})
const selectedMemberIds = ref<number[]>([])

const deletingGroup = ref<GroupSummary | null>(null)
const deleteConfirmInput = ref('')
const deletingBusy = ref(false)

const otherUsers = computed(() =>
  props.serverUsers.filter((u) => u.id !== auth.user?.id && u.is_active)
)

async function loadAllGroups() {
  loading.value = true
  try {
    const { data } = await api.get<GroupSummary[]>('/groups/all')
    allGroups.value = data
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to load groups'))
  } finally {
    loading.value = false
  }
}

async function handleCreateGroup() {
  if (!createForm.name.trim()) return
  creating.value = true
  try {
    const grp = await groupsStore.createGroup({
      name: createForm.name.trim(),
      movie_list_heading: createForm.movie_list_heading.trim() || undefined,
      include_self: createForm.include_self,
      member_ids: selectedMemberIds.value,
    })
    createForm.name = ''
    createForm.movie_list_heading = ''
    selectedMemberIds.value = []
    await loadAllGroups()
    emit('changed')
    toast.success(`Created group "${grp.name}"`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to create group'))
  } finally {
    creating.value = false
  }
}

async function switchTo(grp: GroupSummary) {
  await groupsStore.switchGroup(grp.id)
  toast.success(`Switched to "${grp.name}"`)
}

async function joinGroupAsAdmin(grp: GroupSummary) {
  if (!auth.user) return
  joiningGroupId.value = grp.id
  try {
    await api.post(`/groups/${grp.id}/members`, {
      user_id: auth.user.id,
      is_admin: true,
    })
    await Promise.all([groupsStore.fetchGroups(grp.id), loadAllGroups()])
    emit('changed')
    toast.success(`Joined "${grp.name}"`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to join group'))
  } finally {
    joiningGroupId.value = null
  }
}

function openDeleteModal(grp: GroupSummary) {
  deletingGroup.value = grp
  deleteConfirmInput.value = ''
}

function closeDeleteModal() {
  if (deletingBusy.value) return
  deletingGroup.value = null
  deleteConfirmInput.value = ''
}

async function confirmDeleteGroup() {
  if (!deletingGroup.value || deleteConfirmInput.value.trim() !== deletingGroup.value.name) return
  const target = deletingGroup.value
  deletingBusy.value = true
  try {
    await groupsStore.deleteGroup(target.id)
    deletingGroup.value = null
    deleteConfirmInput.value = ''
    await loadAllGroups()
    emit('changed')
    toast.success(`Deleted group "${target.name}" (all user accounts preserved)`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to delete group'))
  } finally {
    deletingBusy.value = false
  }
}

defineExpose({ loadAllGroups })
onMounted(loadAllGroups)
</script>
