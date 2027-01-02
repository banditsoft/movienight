<template>
  <section
    v-if="groupsStore.activeGroup"
    class="rounded-2xl bg-navy-850 border border-navy-700/80 p-5 sm:p-6 space-y-6"
  >
    <div>
      <h2 class="text-lg font-bold text-white">Group Branding</h2>
      <p class="text-xs text-slate-400 mt-0.5">
        Customize the group name and optional uploaded header logo for
        <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>.
        App branding stays fixed as Movie Night.
      </p>
    </div>

    <!-- Side-by-Side Dark & Light Header Preview -->
    <div class="space-y-2">
      <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
        Page Header Preview
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <!-- Dark Mode Preview (hardcoded colors so it stays accurate even when Light Mode is active) -->
        <div
          class="rounded-xl border px-4 py-3.5 space-y-1.5"
          style="background-color: #0a0f1c; border-color: #263350;"
        >
          <div class="text-[10px] font-semibold uppercase tracking-wider" style="color: #64748b;">
            Dark Mode
          </div>
          <div class="flex items-center gap-2.5 min-w-0">
            <span v-if="currentLogoUrl" :class="logoFrameClass(currentLogoBg)">
              <img
                :src="currentLogoUrl"
                :alt="groupName.trim() || groupsStore.activeGroup.name"
                class="h-full w-full object-contain"
              />
            </span>
            <span
              class="text-xs font-semibold uppercase tracking-wider truncate"
              style="color: #94a3b8;"
            >
              {{ groupName.trim() || groupsStore.activeGroup.name }}
            </span>
          </div>
          <div class="text-lg font-bold tracking-tight truncate" style="color: #ffffff;">
            Watchlist
          </div>
        </div>

        <!-- Light Mode Preview (hardcoded colors so it stays accurate even when Dark Mode is active) -->
        <div
          class="rounded-xl border px-4 py-3.5 space-y-1.5"
          style="background-color: #f1f5f9; border-color: #cbd5e1;"
        >
          <div class="text-[10px] font-semibold uppercase tracking-wider" style="color: #64748b;">
            Light Mode
          </div>
          <div class="flex items-center gap-2.5 min-w-0">
            <span v-if="currentLogoUrl" :class="logoFrameClass(currentLogoBg)">
              <img
                :src="currentLogoUrl"
                :alt="groupName.trim() || groupsStore.activeGroup.name"
                class="h-full w-full object-contain"
              />
            </span>
            <span
              class="text-xs font-semibold uppercase tracking-wider truncate"
              style="color: #475569;"
            >
              {{ groupName.trim() || groupsStore.activeGroup.name }}
            </span>
          </div>
          <div class="text-lg font-bold tracking-tight truncate" style="color: #0f172a;">
            Watchlist
          </div>
        </div>
      </div>
    </div>

    <!-- Group Name -->
    <form class="space-y-3" @submit.prevent="saveGroupName">
      <div>
        <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Name *</label>
        <input
          v-model="groupName"
          required
          type="text"
          maxlength="100"
          placeholder="Friends"
          class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
      </div>

      <button
        type="submit"
        :disabled="savingName || !groupName.trim()"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
      >
        {{ savingName ? 'Saving...' : 'Save Group Name' }}
      </button>
    </form>

    <!-- Group Logo Upload -->
    <div class="pt-5 border-t border-navy-700/70 space-y-4">
      <div>
        <h3 class="text-sm font-semibold text-white">Group Logo (optional)</h3>
        <p class="text-xs text-slate-400 mt-0.5">
          Upload an image shown beside your group name in the page header.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-4">
        <div
          class="h-14 w-14 shrink-0 rounded-xl border flex items-center justify-center overflow-hidden p-1.5"
          :class="currentLogoUrl
            ? currentLogoBg === 'light'
              ? 'bg-white border-slate-200 shadow-sm'
              : currentLogoBg === 'dark'
                ? 'bg-slate-900 border-slate-700 shadow-sm'
                : 'bg-navy-900 border-navy-700'
            : 'bg-navy-900/60 border-dashed border-navy-700 text-slate-500'"
        >
          <img
            v-if="currentLogoUrl"
            :src="currentLogoUrl"
            :alt="groupsStore.activeGroup.name"
            class="h-full w-full object-contain"
          />
          <ImageIcon v-else class="h-5 w-5" />
        </div>

        <div class="flex flex-wrap items-center gap-2.5">
          <label
            class="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold cursor-pointer transition-colors"
            :class="{ 'opacity-50 pointer-events-none': logoBusy }"
          >
            <Upload class="h-3.5 w-3.5" />
            <span>{{ uploadingLogo ? 'Uploading...' : currentLogoUrl ? 'Replace Logo' : 'Upload Logo' }}</span>
            <input
              ref="logoFileInput"
              type="file"
              accept="image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp"
              class="sr-only"
              :disabled="logoBusy"
              @change="onLogoFileSelected"
            />
          </label>

          <button
            v-if="currentLogoUrl"
            type="button"
            :disabled="logoBusy"
            class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-rose-500/40 bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 text-xs font-semibold disabled:opacity-50 transition-colors"
            @click="removeLogo"
          >
            <Trash2 class="h-3.5 w-3.5" />
            <span>{{ removingLogo ? 'Removing...' : 'Remove Logo' }}</span>
          </button>
        </div>
      </div>

      <!-- Optional Logo Backing (helps transparent logos stay visible in both Light & Dark Mode) -->
      <div v-if="currentLogoUrl" class="space-y-2 pt-1">
        <div class="text-xs font-medium text-slate-300">Logo Backing</div>
        <div class="grid grid-cols-3 gap-2 max-w-sm">
          <button
            v-for="opt in backingOptions"
            :key="opt.id"
            type="button"
            :disabled="savingBg || logoBusy"
            class="inline-flex items-center justify-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold transition-colors disabled:opacity-50"
            :class="currentLogoBg === opt.id
              ? 'bg-brand-500 border-brand-500 text-white shadow-sm'
              : 'bg-navy-900 border-navy-700 text-slate-300 hover:bg-navy-800'"
            @click="setLogoBacking(opt.id)"
          >
            <span
              class="h-3 w-3 rounded-full border shrink-0"
              :style="opt.swatchStyle"
            />
            <span>{{ opt.label }}</span>
          </button>
        </div>
        <p class="text-[11px] text-slate-500">
          Add a light or dark backing tile if a transparent logo blends into Light or Dark Mode.
        </p>
      </div>

      <p class="text-[11px] text-slate-500">
        PNG, JPG, or WebP up to 2 MB. Images are automatically resized to 128×128 px and stored safely on your server.
      </p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Image as ImageIcon, Trash2, Upload } from 'lucide-vue-next'
import { extractApiError } from '@/services/api'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'
import type { GroupLogoBg } from '@/types'

const MAX_LOGO_BYTES = 2 * 1024 * 1024
const ALLOWED_MIME_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp'])

const emit = defineEmits<{
  (e: 'updated'): void
}>()

const groupsStore = useGroupsStore()
const toast = useToastStore()

const groupName = ref('')
const savingName = ref(false)
const savingBg = ref(false)
const uploadingLogo = ref(false)
const removingLogo = ref(false)
const logoFileInput = ref<HTMLInputElement | null>(null)

const logoBusy = computed(() => uploadingLogo.value || removingLogo.value)
const currentLogoUrl = computed(() => groupsStore.activeGroup?.logo_url?.trim() || '')
const currentLogoBg = computed<GroupLogoBg>(() => groupsStore.activeGroup?.logo_bg || 'none')

const backingOptions: { id: GroupLogoBg; label: string; swatchStyle: string }[] = [
  {
    id: 'none',
    label: 'None',
    swatchStyle: 'background: repeating-conic-gradient(#64748b 0% 25%, #cbd5e1 0% 50%) 50% / 6px 6px; border-color: #94a3b8;',
  },
  {
    id: 'light',
    label: 'Light',
    swatchStyle: 'background-color: #ffffff; border-color: #cbd5e1;',
  },
  {
    id: 'dark',
    label: 'Dark',
    swatchStyle: 'background-color: #0f172a; border-color: #475569;',
  },
]

function logoFrameClass(bg: GroupLogoBg): string {
  if (bg === 'light') {
    return 'h-8 w-8 shrink-0 rounded-lg bg-white border border-slate-200/90 p-1 shadow-sm flex items-center justify-center'
  }
  if (bg === 'dark') {
    return 'h-8 w-8 shrink-0 rounded-lg bg-slate-900 border border-slate-700/90 p-1 shadow-sm flex items-center justify-center'
  }
  return 'h-7 w-7 shrink-0 rounded-lg flex items-center justify-center'
}

function syncForm() {
  const grp = groupsStore.activeGroup
  if (!grp) return
  groupName.value = grp.name
}

watch(() => groupsStore.activeGroup, syncForm, { immediate: true })

async function saveGroupName() {
  const grp = groupsStore.activeGroup
  if (!grp || !groupName.value.trim()) return
  savingName.value = true
  try {
    await groupsStore.updateGroup(grp.id, {
      name: groupName.value.trim(),
    })
    syncForm()
    emit('updated')
    toast.success('Group name saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save group name'))
  } finally {
    savingName.value = false
  }
}

async function setLogoBacking(next: GroupLogoBg) {
  const grp = groupsStore.activeGroup
  if (!grp || currentLogoBg.value === next) return
  savingBg.value = true
  try {
    await groupsStore.updateGroup(grp.id, { logo_bg: next })
    emit('updated')
    toast.success(`Logo backing set to ${next}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to update logo backing'))
  } finally {
    savingBg.value = false
  }
}

function resetFileInput() {
  if (logoFileInput.value) {
    logoFileInput.value.value = ''
  }
}

async function onLogoFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  const grp = groupsStore.activeGroup
  if (!file || !grp) return

  if (file.type && !ALLOWED_MIME_TYPES.has(file.type)) {
    toast.error('Please upload a PNG, JPG, or WebP image.')
    resetFileInput()
    return
  }
  if (file.size > MAX_LOGO_BYTES) {
    toast.error('Logo image must be 2 MB or smaller.')
    resetFileInput()
    return
  }

  uploadingLogo.value = true
  try {
    await groupsStore.uploadGroupLogo(grp.id, file)
    emit('updated')
    toast.success('Group logo updated')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to upload group logo'))
  } finally {
    uploadingLogo.value = false
    resetFileInput()
  }
}

async function removeLogo() {
  const grp = groupsStore.activeGroup
  if (!grp) return
  removingLogo.value = true
  try {
    await groupsStore.deleteGroupLogo(grp.id)
    emit('updated')
    toast.success('Group logo removed')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to remove group logo'))
  } finally {
    removingLogo.value = false
  }
}
</script>
