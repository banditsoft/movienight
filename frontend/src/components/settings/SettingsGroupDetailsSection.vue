<template>
  <section
    v-if="groupsStore.activeGroup"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-4"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Group Details</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Customize the name, movie list heading, and optional logo for
        <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>.
      </p>
    </div>

    <form class="space-y-4" @submit.prevent="saveGroupDetails">
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Name *</label>
          <input
            v-model="groupForm.name"
            required
            type="text"
            maxlength="100"
            placeholder="Friends"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie List Heading</label>
          <input
            v-model="groupForm.movie_list_heading"
            type="text"
            maxlength="100"
            placeholder="Shared Movie List"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      <div>
        <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Logo URL (optional)</label>
        <input
          v-model="groupForm.logo_url"
          type="text"
          maxlength="255"
          placeholder="https://example.com/logo.png"
          class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <p class="text-[11px] text-slate-500 mt-1">Leave blank to use the default server logo/icon.</p>
      </div>

      <button
        type="submit"
        :disabled="saving || !groupForm.name.trim()"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
      >
        {{ saving ? 'Saving...' : 'Save Group Details' }}
      </button>
    </form>
  </section>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { extractApiError } from '@/services/api'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'

const emit = defineEmits<{
  (e: 'updated'): void
}>()

const groupsStore = useGroupsStore()
const toast = useToastStore()

const groupForm = reactive({
  name: '',
  movie_list_heading: '',
  logo_url: '',
})
const saving = ref(false)

function syncForm() {
  const grp = groupsStore.activeGroup
  if (!grp) return
  groupForm.name = grp.name
  groupForm.movie_list_heading = grp.movie_list_heading
  groupForm.logo_url = grp.logo_url
}

watch(() => groupsStore.activeGroup, syncForm, { immediate: true })

async function saveGroupDetails() {
  const grp = groupsStore.activeGroup
  if (!grp || !groupForm.name.trim()) return
  saving.value = true
  try {
    await groupsStore.updateGroup(grp.id, {
      name: groupForm.name.trim(),
      movie_list_heading: groupForm.movie_list_heading.trim() || 'Shared Movie List',
      logo_url: groupForm.logo_url.trim(),
    })
    syncForm()
    emit('updated')
    toast.success('Group details saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save group details'))
  } finally {
    saving.value = false
  }
}
</script>
