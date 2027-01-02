<template>
  <div class="max-w-5xl space-y-6">
    <!-- Main Header (always shown on desktop; on mobile shown only on the drill-down menu) -->
    <div :class="selectedSectionId ? 'hidden md:block' : 'block'">
      <h1 class="text-3xl font-bold tracking-tight text-white">Settings</h1>
      <p class="text-slate-300 mt-1 text-[15px]">
        {{ headerSubtitle }}
      </p>
    </div>

    <!-- Desktop Scope Pills (Account | Group | Server Admin) -->
    <div
      v-if="navGroups.length > 1"
      class="hidden md:inline-flex rounded-xl bg-navy-900 border border-navy-700/80 p-1 gap-1"
      role="tablist"
      aria-label="Settings scope"
    >
      <button
        v-for="group in navGroups"
        :key="group.id"
        type="button"
        role="tab"
        :aria-selected="activeDesktopGroup.id === group.id"
        class="px-4 py-2 rounded-lg text-sm font-semibold transition-colors"
        :class="activeDesktopGroup.id === group.id
          ? 'bg-brand-500 text-white shadow-sm'
          : 'text-slate-300 hover:text-white hover:bg-navy-800'"
        @click="selectScope(group.id)"
      >
        {{ group.tabLabel }}
      </button>
    </div>

    <!-- Mobile Detail Back Header -->
    <div v-if="selectedSectionId && activeSectionMeta" class="md:hidden flex items-center justify-between gap-3">
      <button
        type="button"
        class="inline-flex items-center gap-2 px-3 py-2 -ml-1 rounded-xl bg-navy-850 border border-navy-700/80 text-sm font-semibold text-slate-200 hover:text-white hover:bg-navy-800 transition-colors"
        @click="backToMobileMenu"
      >
        <ArrowLeft class="h-4 w-4" />
        <span>Settings</span>
      </button>
      <span class="text-xs font-semibold uppercase tracking-wider text-slate-400 truncate">
        {{ activeSectionMeta.groupLabel }}
      </span>
    </div>

    <!-- Mobile Grouped Drill-Down Menu -->
    <div v-if="!selectedSectionId" class="md:hidden space-y-5">
      <div v-for="group in navGroups" :key="group.id" class="space-y-2">
        <div class="px-1 text-xs font-semibold uppercase tracking-wider text-slate-400 truncate">
          {{ group.label }}
        </div>
        <div class="rounded-2xl bg-navy-850 border border-navy-700/80 divide-y divide-navy-700/60 overflow-hidden">
          <button
            v-for="item in group.items"
            :key="item.id"
            type="button"
            class="w-full flex items-center gap-3.5 px-4 py-3.5 text-left hover:bg-navy-800/70 active:bg-navy-800 transition-colors"
            @click="selectSection(item.id, 'mobile')"
          >
            <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-navy-800/80 border border-navy-700/70 text-brand-500">
              <component :is="item.icon" class="h-4 w-4" />
            </span>
            <span class="flex-1 min-w-0">
              <span class="block text-sm font-semibold text-white truncate">{{ item.label }}</span>
              <span class="block text-xs text-slate-400 truncate mt-0.5">{{ item.description }}</span>
            </span>
            <ChevronRight class="h-4 w-4 shrink-0 text-slate-500" />
          </button>
        </div>
      </div>
    </div>

    <!-- Desktop Master-Detail + Mobile Active Detail Pane -->
    <div class="md:flex md:items-start md:gap-8">
      <!-- Desktop Sticky Sub-Navigation (filtered to active scope) -->
      <aside class="hidden md:block w-56 shrink-0 sticky top-8">
        <nav :aria-label="`${activeDesktopGroup.tabLabel} settings`" class="space-y-1">
          <div
            v-if="activeDesktopGroup.id === 'group' && groupsStore.activeGroup"
            class="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400 truncate"
            :title="groupsStore.activeGroup.name"
          >
            {{ groupsStore.activeGroup.name }}
          </div>
          <button
            v-for="item in activeDesktopGroup.items"
            :key="item.id"
            type="button"
            :aria-current="desktopActiveSectionId === item.id ? 'page' : undefined"
            class="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition-colors text-left"
            :class="desktopActiveSectionId === item.id
              ? 'bg-brand-500 text-white shadow-sm'
              : 'text-slate-300 hover:text-white hover:bg-navy-850'"
            @click="selectSection(item.id, 'desktop')"
          >
            <component
              :is="item.icon"
              class="h-4 w-4 shrink-0"
              :class="desktopActiveSectionId === item.id ? 'text-white' : 'text-slate-400'"
            />
            <span class="truncate">{{ item.label }}</span>
          </button>
        </nav>
      </aside>

      <!-- Active Section Content -->
      <div
        class="flex-1 min-w-0"
        :class="selectedSectionId ? 'block' : 'hidden md:block'"
      >
        <div :class="isWideSection ? 'w-full' : 'max-w-2xl'">
          <SettingsAppearanceSection v-if="desktopActiveSectionId === 'appearance'" />

          <SettingsProfileSection v-else-if="desktopActiveSectionId === 'profile'" />

          <SettingsNotificationsSection v-else-if="desktopActiveSectionId === 'notifications'" />

          <SettingsGroupDetailsSection
            v-else-if="showGroupSection && desktopActiveSectionId === 'group-details'"
          />

          <SettingsGroupPickerSection
            v-else-if="showGroupSection && desktopActiveSectionId === 'group-picker'"
          />

          <SettingsGroupTransferSection
            v-else-if="showGroupSection && desktopActiveSectionId === 'group-transfer'"
          />

          <ServerGroupsAdminCard
            v-else-if="auth.isAdmin && desktopActiveSectionId === 'admin-groups'"
            :server-users="serverUsers"
            @changed="loadServerUsers(true)"
          />

          <ServerUsersAdminCard
            v-else-if="auth.isAdmin && desktopActiveSectionId === 'admin-users'"
            :users="serverUsers"
            :loading="loadingServerUsers"
            @changed="loadServerUsers(true)"
          />

          <SettingsAdminBackupSection
            v-else-if="auth.isAdmin && desktopActiveSectionId === 'admin-backup'"
            @restored="handleBackupRestored"
          />

          <template v-else-if="auth.isAdmin && adminConfigMode">
            <div
              v-if="loadingAdminSettings && !adminSettings"
              class="rounded-2xl bg-navy-850 border border-navy-700/80 p-10 flex justify-center"
            >
              <div class="h-6 w-6 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
            </div>
            <SettingsAdminConfigSection
              v-else
              :mode="adminConfigMode"
              :settings="adminSettings"
              @updated="applyAdminSettings"
            />
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, type Component } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeft,
  ArrowLeftRight,
  Bell,
  ChevronRight,
  Clapperboard,
  Database,
  Dices,
  Layers,
  Mail,
  Palette,
  Plug,
  Shield,
  Sparkles,
  UserCog,
  Users,
} from 'lucide-vue-next'
import ServerGroupsAdminCard from '@/components/ServerGroupsAdminCard.vue'
import ServerUsersAdminCard from '@/components/ServerUsersAdminCard.vue'
import SettingsAdminBackupSection from '@/components/settings/SettingsAdminBackupSection.vue'
import SettingsAdminConfigSection from '@/components/settings/SettingsAdminConfigSection.vue'
import SettingsAppearanceSection from '@/components/settings/SettingsAppearanceSection.vue'
import SettingsGroupDetailsSection from '@/components/settings/SettingsGroupDetailsSection.vue'
import SettingsGroupPickerSection from '@/components/settings/SettingsGroupPickerSection.vue'
import SettingsGroupTransferSection from '@/components/settings/SettingsGroupTransferSection.vue'
import SettingsNotificationsSection from '@/components/settings/SettingsNotificationsSection.vue'
import SettingsProfileSection from '@/components/settings/SettingsProfileSection.vue'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import { useGroupsStore } from '@/stores/groups'
import type { AdminSettingsResponse, ServerUser } from '@/types'

type SectionId =
  | 'appearance'
  | 'profile'
  | 'notifications'
  | 'group-details'
  | 'group-picker'
  | 'group-transfer'
  | 'admin-groups'
  | 'admin-users'
  | 'admin-branding'
  | 'admin-smtp'
  | 'admin-integrations'
  | 'admin-backup'
  | 'admin-sessions'

interface NavItem {
  id: SectionId
  label: string
  description: string
  icon: Component
}

type NavGroupId = 'account' | 'group' | 'admin'

interface NavGroup {
  id: NavGroupId
  tabLabel: string
  label: string
  items: NavItem[]
}

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const configStore = useConfigStore()
const groupsStore = useGroupsStore()

const showGroupSection = computed(() => Boolean(groupsStore.activeGroup && groupsStore.isGroupAdmin))

const headerSubtitle = computed(() => {
  if (auth.isAdmin) {
    return 'Manage your account, active group, and server administration settings.'
  }
  if (showGroupSection.value) {
    return 'Manage your account preferences and active group settings.'
  }
  return 'Manage your appearance, profile, password, and notification preferences.'
})

const navGroups = computed<NavGroup[]>(() => {
  const groups: NavGroup[] = [
    {
      id: 'account',
      tabLabel: 'Account',
      label: 'Account',
      items: [
        {
          id: 'appearance',
          label: 'Appearance',
          description: 'Theme mode, accent color & movies per page',
          icon: Palette,
        },
        {
          id: 'profile',
          label: 'Profile & Security',
          description: 'Avatar, display name, email & password',
          icon: UserCog,
        },
        {
          id: 'notifications',
          label: 'Notifications',
          description: 'In-app event alerts & push notifications',
          icon: Bell,
        },
      ],
    },
  ]

  if (showGroupSection.value && groupsStore.activeGroup) {
    groups.push({
      id: 'group',
      tabLabel: 'Group',
      label: `Group · ${groupsStore.activeGroup.name}`,
      items: [
        {
          id: 'group-details',
          label: 'Group Details',
          description: 'Name, movie list heading & group logo',
          icon: Clapperboard,
        },
        {
          id: 'group-picker',
          label: 'Feature Film',
          description: 'Max nominations per user & pick history',
          icon: Dices,
        },
        {
          id: 'group-transfer',
          label: 'Export & Import',
          description: 'Transfer group movies as JSON',
          icon: ArrowLeftRight,
        },
      ],
    })
  }

  if (auth.isAdmin) {
    groups.push({
      id: 'admin',
      tabLabel: 'Server Admin',
      label: 'Server Admin',
      items: [
        {
          id: 'admin-groups',
          label: 'Movie Groups',
          description: 'Create, switch or delete movie clubs',
          icon: Layers,
        },
        {
          id: 'admin-users',
          label: 'Server Users',
          description: 'Accounts, roles, status & reset links',
          icon: Users,
        },
        {
          id: 'admin-branding',
          label: 'Branding',
          description: 'Default headings & sidebar logo',
          icon: Sparkles,
        },
        {
          id: 'admin-smtp',
          label: 'Email (SMTP)',
          description: 'Mail relay config & test email',
          icon: Mail,
        },
        {
          id: 'admin-integrations',
          label: 'Integrations',
          description: 'TMDB API key & Web Push contact',
          icon: Plug,
        },
        {
          id: 'admin-backup',
          label: 'Backup & Restore',
          description: 'Full server database JSON backup',
          icon: Database,
        },
        {
          id: 'admin-sessions',
          label: 'Sessions',
          description: 'Session duration & sign out all devices',
          icon: Shield,
        },
      ],
    })
  }

  return groups
})

const validSectionIds = computed(() => {
  const set = new Set<SectionId>()
  for (const g of navGroups.value) {
    for (const item of g.items) {
      set.add(item.id)
    }
  }
  return set
})

const selectedSectionId = computed<SectionId | null>(() => {
  const raw = route.query.section
  const value = Array.isArray(raw) ? raw[0] : raw
  if (typeof value === 'string' && validSectionIds.value.has(value as SectionId)) {
    return value as SectionId
  }
  return null
})

const desktopActiveSectionId = computed<SectionId>(() => selectedSectionId.value ?? 'appearance')

const activeDesktopGroup = computed<NavGroup>(() => {
  const current = desktopActiveSectionId.value
  return (
    navGroups.value.find((group) => group.items.some((item) => item.id === current)) ??
    navGroups.value[0]
  )
})

const lastSectionByGroup: Record<NavGroupId, SectionId> = {
  account: 'appearance',
  group: 'group-details',
  admin: 'admin-groups',
}

watch(
  desktopActiveSectionId,
  (section) => {
    const owner = navGroups.value.find((group) => group.items.some((item) => item.id === section))
    if (owner) {
      lastSectionByGroup[owner.id] = section
    }
  },
  { immediate: true }
)

function selectScope(groupId: NavGroupId) {
  const group = navGroups.value.find((g) => g.id === groupId)
  if (!group || group.items.length === 0) return
  const remembered = lastSectionByGroup[groupId]
  const target = group.items.some((item) => item.id === remembered)
    ? remembered
    : group.items[0].id
  selectSection(target, 'desktop')
}

const activeSectionMeta = computed(() => {
  const current = selectedSectionId.value
  if (!current) return null
  for (const group of navGroups.value) {
    const found = group.items.find((item) => item.id === current)
    if (found) {
      return { ...found, groupLabel: group.label }
    }
  }
  return null
})

const isWideSection = computed(
  () => desktopActiveSectionId.value === 'admin-groups' || desktopActiveSectionId.value === 'admin-users'
)

const adminConfigMode = computed<'branding' | 'smtp' | 'integrations' | 'sessions' | null>(() => {
  switch (desktopActiveSectionId.value) {
    case 'admin-branding':
      return 'branding'
    case 'admin-smtp':
      return 'smtp'
    case 'admin-integrations':
      return 'integrations'
    case 'admin-sessions':
      return 'sessions'
    default:
      return null
  }
})

function selectSection(id: SectionId, source: 'desktop' | 'mobile') {
  const nextQuery = { ...route.query, section: id }
  if (source === 'mobile') {
    router.push({ path: '/settings', query: nextQuery })
  } else {
    router.replace({ path: '/settings', query: nextQuery })
  }
  window.scrollTo(0, 0)
}

function backToMobileMenu() {
  const nextQuery = { ...route.query }
  delete nextQuery.section
  router.push({ path: '/settings', query: nextQuery })
  window.scrollTo(0, 0)
}

// Lazy-loaded Server Admin state
const serverUsers = ref<ServerUser[]>([])
const serverUsersLoaded = ref(false)
const loadingServerUsers = ref(false)

const adminSettings = ref<AdminSettingsResponse | null>(null)
const loadingAdminSettings = ref(false)

async function loadServerUsers(force = false) {
  if (!auth.isAdmin) return
  if (serverUsersLoaded.value && !force) return
  loadingServerUsers.value = true
  try {
    const { data } = await api.get<ServerUser[]>('/admin/users')
    serverUsers.value = data
    serverUsersLoaded.value = true
  } catch {
    // Non-fatal
  } finally {
    loadingServerUsers.value = false
  }
}

async function loadAdminSettings(force = false) {
  if (!auth.isAdmin) return
  if (adminSettings.value && !force) return
  loadingAdminSettings.value = true
  try {
    const { data } = await api.get<AdminSettingsResponse>('/admin/settings')
    applyAdminSettings(data)
  } catch {
    // Keep defaults
  } finally {
    loadingAdminSettings.value = false
  }
}

function applyAdminSettings(data: AdminSettingsResponse) {
  adminSettings.value = data
  configStore.applyConfig({
    sidebar_heading: data.sidebar_heading,
    movie_list_heading: data.movie_list_heading,
    sidebar_logo_url: data.sidebar_logo_url,
    email_enabled: data.smtp_configured,
  })
}

async function handleBackupRestored() {
  serverUsersLoaded.value = false
  adminSettings.value = null
  if (auth.isAdmin) {
    await Promise.all([loadServerUsers(true), loadAdminSettings(true)])
  }
}

// Lazy-load admin endpoints only when their sections are opened
watch(
  desktopActiveSectionId,
  (section) => {
    if (!auth.isAdmin) return
    if (section === 'admin-groups' || section === 'admin-users') {
      void loadServerUsers()
    } else if (
      section === 'admin-branding' ||
      section === 'admin-smtp' ||
      section === 'admin-integrations' ||
      section === 'admin-sessions'
    ) {
      void loadAdminSettings()
    }
  },
  { immediate: true }
)

// Clean up invalid ?section query if permissions or active group change
watch(
  [validSectionIds, () => route.query.section],
  () => {
    const raw = route.query.section
    const value = Array.isArray(raw) ? raw[0] : raw
    if (value && !validSectionIds.value.has(value as SectionId)) {
      const nextQuery = { ...route.query }
      delete nextQuery.section
      router.replace({ path: '/settings', query: nextQuery })
    }
  },
  { immediate: true }
)
</script>
