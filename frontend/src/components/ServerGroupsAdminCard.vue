<template>
  <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
      <div>
        <div class="flex items-center gap-2.5">
          <h2 class="text-lg font-bold text-white">Movie Groups</h2>
          <span
            v-if="allGroups.length > 0"
            class="px-2 py-0.5 rounded-full bg-navy-800 border border-navy-700 text-[11px] font-semibold text-slate-300"
          >
            {{ allGroups.length }}
          </span>
        </div>
        <p class="text-xs text-slate-400 mt-0.5">
          Create isolated movie clubs (e.g. Friends, Family) on this server, or delete a group to clear its data while keeping user accounts intact.
        </p>
      </div>

      <button
        type="button"
        class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold shadow-sm shrink-0 transition-colors"
        @click="openCreateModal"
      >
        <Plus class="h-4 w-4" />
        <span>New Group</span>
      </button>
    </div>

    <!-- Loading -->
    <div v-if="loading && allGroups.length === 0" class="py-8 flex justify-center">
      <div class="h-6 w-6 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <!-- Existing Groups -->
    <template v-else-if="allGroups.length > 0">
      <!-- Mobile Cards -->
      <div class="md:hidden space-y-3">
        <div
          v-for="grp in allGroups"
          :key="grp.id"
          class="rounded-xl border border-navy-700/70 bg-navy-900/60 p-4 space-y-3"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-semibold text-white truncate">{{ grp.name }}</span>
                <span
                  v-if="grp.id === groupsStore.activeGroupId"
                  class="px-1.5 py-0.5 rounded bg-brand-500/20 text-brand-500 text-[10px] font-semibold uppercase"
                >
                  Active
                </span>
              </div>
              <div class="text-xs text-slate-400 mt-0.5 truncate">{{ grp.movie_list_heading }}</div>
            </div>
          </div>

          <div class="flex items-center gap-3 text-xs text-slate-300">
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-navy-800/80 border border-navy-700/60">
              <Users class="h-3.5 w-3.5 text-slate-400" />
              {{ grp.member_count }} {{ grp.member_count === 1 ? 'member' : 'members' }}
            </span>
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-navy-800/80 border border-navy-700/60">
              <Film class="h-3.5 w-3.5 text-slate-400" />
              {{ grp.movie_count }} {{ grp.movie_count === 1 ? 'movie' : 'movies' }}
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-2 pt-1 border-t border-navy-700/60">
            <button
              v-if="grp.is_member && grp.id !== groupsStore.activeGroupId"
              type="button"
              class="px-3 py-1.5 rounded-lg bg-brand-500/15 hover:bg-brand-500/25 border border-brand-500/30 text-xs text-brand-500 font-semibold transition-colors"
              @click="switchTo(grp)"
            >
              Switch
            </button>
            <button
              v-if="!grp.is_member"
              type="button"
              :disabled="joiningGroupId === grp.id"
              class="px-3 py-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-xs text-emerald-400 font-semibold disabled:opacity-50 transition-colors"
              @click="joinGroupAsAdmin(grp)"
            >
              {{ joiningGroupId === grp.id ? 'Joining...' : 'Join Group' }}
            </button>
            <button
              type="button"
              class="ml-auto px-3 py-1.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-xs text-rose-400 font-semibold transition-colors"
              @click="openDeleteModal(grp)"
            >
              Delete
            </button>
          </div>
        </div>
      </div>

      <!-- Desktop Table -->
      <div class="hidden md:block overflow-x-auto rounded-xl border border-navy-700/70">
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
                    class="px-1.5 py-0.5 rounded bg-brand-500/20 text-brand-500 text-[10px] font-semibold uppercase"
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
                  class="text-xs text-brand-500 hover:underline font-medium"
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
    </template>

    <!-- Empty State -->
    <div
      v-else
      class="rounded-xl border border-dashed border-navy-700 bg-navy-900/40 p-6 text-center space-y-3"
    >
      <p class="text-sm text-slate-400">No movie groups exist on this server yet.</p>
      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold"
        @click="openCreateModal"
      >
        <Plus class="h-3.5 w-3.5" />
        Create Your First Group
      </button>
    </div>

    <!-- Create New Group Modal -->
    <div
      v-if="createModalOpen"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
      @click.self="closeCreateModal"
    >
      <form
        class="w-full max-w-lg rounded-2xl bg-navy-900 border border-navy-700/80 p-6 shadow-2xl space-y-4 max-h-[90vh] overflow-y-auto"
        @submit.prevent="handleCreateGroup"
      >
        <div class="flex items-start justify-between gap-3">
          <div>
            <h3 class="text-lg font-bold text-white">Create New Group</h3>
            <p class="text-xs text-slate-400 mt-0.5">
              Start an isolated movie club with its own watchlist, ratings, and picker history.
            </p>
          </div>
          <button
            type="button"
            class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800 transition-colors"
            aria-label="Close modal"
            @click="closeCreateModal"
          >
            <X class="h-4 w-4" />
          </button>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Name *</label>
            <input
              v-model="createForm.name"
              required
              maxlength="100"
              type="text"
              placeholder="e.g. Family Movie Night"
              class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie List Heading</label>
            <input
              v-model="createForm.movie_list_heading"
              maxlength="100"
              type="text"
              placeholder="Shared Movie List"
              class="w-full rounded-xl bg-navy-850 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-4">
          <label class="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
            <input
              v-model="createForm.include_self"
              type="checkbox"
              class="rounded border-navy-600 bg-navy-850 text-brand-500 focus:ring-brand-500"
            />
            Add me to this group
          </label>
        </div>

        <div v-if="otherUsers.length > 0" class="space-y-2">
          <div class="text-xs font-medium text-slate-300">Add existing users (optional)</div>
          <div class="flex flex-wrap gap-2 max-h-36 overflow-y-auto pr-1">
            <label
              v-for="u in otherUsers"
              :key="u.id"
              class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs cursor-pointer transition-colors"
              :class="selectedMemberIds.includes(u.id)
                ? 'bg-brand-500/20 border-brand-500/50 text-white font-medium'
                : 'bg-navy-850 border-navy-700 text-slate-300 hover:bg-navy-800'"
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

        <div class="flex justify-end gap-2 pt-2 border-t border-navy-700/70">
          <button
            type="button"
            class="px-4 py-2 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-navy-800"
            @click="closeCreateModal"
          >
            Cancel
          </button>
          <button
            type="submit"
            :disabled="creating || !createForm.name.trim()"
            class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          >
            <Plus class="h-4 w-4" />
            {{ creating ? 'Creating...' : 'Create Group' }}
          </button>
        </div>
      </form>
    </div>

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
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { AlertTriangle, Film, Plus, Users, X } from 'lucide-vue-next'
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
const createModalOpen = ref(false)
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

function openCreateModal() {
  createForm.name = ''
  createForm.movie_list_heading = ''
  createForm.include_self = true
  selectedMemberIds.value = []
  createModalOpen.value = true
}

function closeCreateModal() {
  if (creating.value) return
  createModalOpen.value = false
}

function onKeydown(event: KeyboardEvent) {
  if (event.key !== 'Escape') return
  if (deletingGroup.value) {
    closeDeleteModal()
  } else if (createModalOpen.value) {
    closeCreateModal()
  }
}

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
    createModalOpen.value = false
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

onMounted(() => {
  loadAllGroups()
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>
