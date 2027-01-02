<template>
  <section
    v-if="groupsStore.activeGroup"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-5"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Feature Film</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Configure how many movies each member can nominate per group poll and manage pick history for
        <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>.
      </p>
    </div>

    <form class="flex flex-col sm:flex-row sm:items-end gap-3" @submit.prevent="savePickerSettings">
      <div class="max-w-xs flex-1">
        <label class="block text-xs font-medium text-slate-300 mb-1.5">
          Max nominations per user (1–5)
        </label>
        <select
          v-model.number="pickerMaxNominations"
          class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        >
          <option v-for="n in 5" :key="n" :value="n">
            {{ n }} movie{{ n === 1 ? '' : 's' }} per user
          </option>
        </select>
      </div>
      <button
        type="submit"
        :disabled="savingPickerSettings"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
      >
        {{ savingPickerSettings ? 'Saving...' : 'Save Setting' }}
      </button>
    </form>

    <div class="pt-4 border-t border-navy-700/70 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <div class="text-sm font-medium text-slate-200">Clear Group Pick History</div>
        <div class="text-xs text-slate-400">
          Removes all past group picker results for {{ groupsStore.activeGroup.name }}.
        </div>
      </div>
      <button
        type="button"
        :disabled="clearingPickerHistory"
        class="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl border border-rose-500/40 bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 text-sm font-semibold disabled:opacity-50 shrink-0"
        @click="clearPickerHistory"
      >
        <Trash2 class="h-4 w-4" />
        {{ clearingPickerHistory ? 'Clearing...' : 'Clear All History' }}
      </button>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Trash2 } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'
import type { PickerSettingsResponse } from '@/types'

const groupsStore = useGroupsStore()
const toast = useToastStore()

const pickerMaxNominations = ref(groupsStore.activeGroup?.picker_max_nominations ?? 1)
const savingPickerSettings = ref(false)
const clearingPickerHistory = ref(false)

async function loadPickerSettings() {
  if (!groupsStore.activeGroup) return
  pickerMaxNominations.value = groupsStore.activeGroup.picker_max_nominations
  try {
    const { data } = await api.get<PickerSettingsResponse>('/picker/settings')
    pickerMaxNominations.value = data.max_nominations
  } catch {
    // Keep group summary default
  }
}

watch(() => groupsStore.activeGroupId, loadPickerSettings, { immediate: true })

async function savePickerSettings() {
  savingPickerSettings.value = true
  try {
    const { data } = await api.put<PickerSettingsResponse>('/picker/settings', {
      max_nominations: pickerMaxNominations.value,
    })
    pickerMaxNominations.value = data.max_nominations
    toast.success('Picker settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save picker settings'))
  } finally {
    savingPickerSettings.value = false
  }
}

async function clearPickerHistory() {
  if (!window.confirm('Clear all group pick history? This cannot be undone.')) return
  clearingPickerHistory.value = true
  try {
    await api.delete('/picker/history')
    toast.success('Group pick history cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear picker history'))
  } finally {
    clearingPickerHistory.value = false
  }
}
</script>
