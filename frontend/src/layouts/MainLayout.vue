<template>
  <div class="min-h-screen bg-navy-950 text-slate-100 flex">
    <!-- Mobile Header -->
    <div class="lg:hidden fixed top-0 inset-x-0 z-40 h-14 bg-navy-900 border-b border-navy-700/80 px-3 grid grid-cols-[1fr_auto_1fr] items-center gap-2">
      <!-- Left: Hamburger + Profile -->
      <div class="justify-self-start flex items-center gap-1">
        <button
          type="button"
          class="p-2 rounded-lg text-slate-300 hover:bg-navy-800"
          @click="mobileMenuOpen = !mobileMenuOpen"
          aria-label="Toggle menu"
        >
          <X v-if="mobileMenuOpen" class="h-5 w-5" />
          <Menu v-else class="h-5 w-5" />
        </button>
        <router-link
          v-if="auth.user && groupsStore.hasGroups"
          :to="`/members/${auth.user.id}`"
          class="p-2 rounded-lg text-slate-300 hover:bg-navy-800"
          aria-label="My profile"
          @click="mobileMenuOpen = false"
        >
          <User class="h-5 w-5" />
        </router-link>
      </div>

      <!-- Center: Fixed App Logo + Title -->
      <router-link
        :to="groupsStore.hasGroups ? '/movies' : '/no-groups'"
        class="justify-self-center flex items-center gap-2 font-bold text-base sm:text-lg text-white min-w-0 max-w-full"
        @click="mobileMenuOpen = false"
      >
        <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-500 text-white">
          <Clapperboard class="h-4.5 w-4.5" />
        </span>
        <span class="truncate">Movie Night</span>
      </router-link>

      <!-- Right: Notifications Bell -->
      <div class="justify-self-end flex items-center">
        <router-link
          to="/notifications"
          class="relative p-2 rounded-lg text-slate-300 hover:bg-navy-800"
          aria-label="Notifications"
          @click="mobileMenuOpen = false"
        >
          <Bell class="h-5 w-5" />
          <span
            v-if="notificationsStore.unreadCount > 0"
            class="absolute top-1 right-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-brand-500 px-1 text-[10px] font-bold text-white"
          >
            {{ notificationsStore.unreadCount > 9 ? '9+' : notificationsStore.unreadCount }}
          </span>
        </router-link>
      </div>
    </div>

    <!-- Mobile backdrop -->
    <div
      v-if="mobileMenuOpen"
      class="lg:hidden fixed inset-0 z-40 bg-black/60"
      @click="mobileMenuOpen = false"
    />

    <!-- Left Sidebar -->
    <aside
      class="fixed lg:static inset-y-0 left-0 z-50 w-60 shrink-0 bg-navy-900 border-r border-navy-700/70 flex flex-col transition-transform duration-200 lg:translate-x-0"
      :class="mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'"
    >
      <!-- Fixed App Brand -->
      <div class="px-5 pt-6 pb-5 flex flex-col items-center border-b border-navy-800/80 gap-3">
        <router-link
          :to="groupsStore.hasGroups ? '/movies' : '/no-groups'"
          class="flex flex-col items-center gap-2 group"
          @click="mobileMenuOpen = false"
        >
          <span class="flex h-12 w-12 items-center justify-center rounded-xl bg-brand-500 shadow-lg shadow-brand-500/25 group-hover:bg-brand-600 transition-colors">
            <Clapperboard class="h-7 w-7 text-white" />
          </span>
          <span class="text-xl font-bold tracking-tight text-white text-center leading-tight">Movie Night</span>
        </router-link>

        <!-- Group Switcher (hidden for single-group users) -->
        <div v-if="groupsStore.hasMultipleGroups" class="w-full relative">
          <label for="group-switcher" class="sr-only">Active Movie Group</label>
          <select
            id="group-switcher"
            :value="groupsStore.activeGroupId ?? ''"
            aria-label="Switch movie group"
            class="w-full appearance-none rounded-xl bg-navy-850 border border-navy-700 hover:border-brand-500/60 pl-3 pr-8 py-2 text-xs font-semibold text-white focus:outline-none focus:ring-2 focus:ring-brand-500 cursor-pointer truncate"
            @change="onGroupChange"
          >
            <option
              v-for="grp in groupsStore.groups"
              :key="grp.id"
              :value="grp.id"
            >
              {{ grp.name }}
            </option>
          </select>
          <ChevronsUpDown class="h-3.5 w-3.5 text-slate-400 pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
        </div>
      </div>

      <!-- Primary Navigation -->
      <nav class="px-3 py-5 space-y-1.5">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 px-4 py-2.5 rounded-xl text-[15px] font-medium transition-colors"
          :class="isNavActive(item.match)
            ? 'bg-gradient-to-r from-brand-500 to-brand-600 text-white shadow-md shadow-brand-600/25'
            : 'text-slate-300 hover:bg-navy-800 hover:text-white'"
          @click="mobileMenuOpen = false"
        >
          <component :is="item.icon" class="h-5 w-5 shrink-0" />
          <span class="flex-1">{{ item.label }}</span>
          <span
            v-if="item.badge && item.badge() > 0"
            class="inline-flex h-5 min-w-[20px] items-center justify-center rounded-full px-1.5 text-[11px] font-bold"
            :class="isNavActive(item.match)
              ? 'bg-white/25 text-white'
              : 'bg-brand-500 text-white'"
          >
            {{ item.badge() > 99 ? '99+' : item.badge() }}
          </span>
        </router-link>
      </nav>

      <!-- Divider -->
      <div class="mx-4 border-t border-navy-700/70" />

      <!-- Users Online (active group only) -->
      <div class="px-5 py-5 flex-1 overflow-y-auto">
        <template v-if="groupsStore.hasGroups">
          <div class="text-xs font-medium text-slate-400 mb-1.5">Users Online</div>
          <div class="flex items-center gap-2 text-xs text-slate-300 mb-4">
            <span class="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]" />
            <span>{{ membersStore.onlineCount }} online</span>
          </div>

          <ul class="space-y-3">
            <li
              v-for="member in membersStore.activeMembers.slice(0, 12)"
              :key="member.id"
            >
              <router-link
                :to="`/members/${member.id}`"
                class="flex items-center gap-2.5 rounded-lg py-0.5 hover:bg-navy-800/60 px-1 -mx-1 transition-colors"
                @click="mobileMenuOpen = false"
              >
                <div class="relative">
                  <UserAvatar
                    :name="member.display_name"
                    :color="member.avatar_color"
                    size="sm"
                    :class="member.is_online ? 'opacity-100' : 'opacity-60'"
                  />
                  <span
                    v-if="member.is_online"
                    class="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-emerald-400 ring-2 ring-navy-900"
                  />
                </div>
                <span
                  class="text-sm truncate"
                  :class="member.is_online ? 'text-slate-100 font-medium' : 'text-slate-400'"
                >
                  {{ member.display_name }}
                </span>
              </router-link>
            </li>
          </ul>
        </template>
      </div>

      <!-- Current User & Logout -->
      <div v-if="auth.user" class="px-4 py-4 border-t border-navy-700/70 flex items-center gap-2.5">
        <UserAvatar
          :name="auth.user.display_name"
          :color="auth.user.avatar_color"
          size="sm"
        />
        <div class="flex-1 min-w-0">
          <div class="text-sm font-medium text-white truncate">{{ auth.user.display_name }}</div>
          <div class="text-[11px] text-slate-400 truncate">
            {{ userRoleLabel }}
          </div>
        </div>
        <button
          type="button"
          title="Sign out"
          class="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800 transition-colors"
          @click="handleLogout"
        >
          <LogOut class="h-4 w-4" />
        </button>
      </div>
    </aside>

    <!-- Main Content -->
    <main class="flex-1 min-w-0 pt-14 lg:pt-0">
      <div class="max-w-6xl mx-auto px-4 sm:px-6 lg:px-10 py-6 lg:py-8">
        <!-- Per-Group Header Branding -->
        <div
          v-if="groupsStore.activeGroup"
          class="mb-4 flex items-center justify-between gap-3"
        >
          <div class="flex items-center gap-2.5 min-w-0">
            <span
              v-if="groupLogoUrl"
              :class="groupLogoFrameClass"
            >
              <img
                :src="groupLogoUrl"
                :alt="groupsStore.activeGroup.name"
                class="h-full w-full object-contain"
                @error="groupLogoBroken = true"
              />
            </span>
            <span class="text-xs font-semibold uppercase tracking-wider text-slate-400 truncate">
              {{ groupsStore.activeGroup.name }}
            </span>
          </div>

          <!-- Compact Mobile Group Switcher (when user belongs to multiple groups) -->
          <div v-if="groupsStore.hasMultipleGroups" class="lg:hidden relative shrink-0 max-w-[180px]">
            <label for="mobile-group-switcher" class="sr-only">Switch movie group</label>
            <select
              id="mobile-group-switcher"
              :value="groupsStore.activeGroupId ?? ''"
              aria-label="Switch movie group"
              class="w-full appearance-none rounded-lg bg-navy-900 border border-navy-700/80 pl-2.5 pr-7 py-1 text-xs font-semibold text-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500 truncate"
              @change="onGroupChange"
            >
              <option
                v-for="grp in groupsStore.groups"
                :key="grp.id"
                :value="grp.id"
              >
                {{ grp.name }}
              </option>
            </select>
            <ChevronsUpDown class="h-3 w-3 text-slate-400 pointer-events-none absolute right-2 top-1/2 -translate-y-1/2" />
          </div>
        </div>

        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Bell, ChevronsUpDown, Clapperboard, Dices, Home, LogOut, Menu, Settings, User, Users, X } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useMembersStore } from '@/stores/members'
import { useNotificationsStore } from '@/stores/notifications'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const groupsStore = useGroupsStore()
const membersStore = useMembersStore()
const notificationsStore = useNotificationsStore()

const mobileMenuOpen = ref(false)
const groupLogoBroken = ref(false)
let pollTimer: number | null = null

const groupLogoUrl = computed(() => {
  const raw = groupsStore.activeGroup?.logo_url?.trim() || ''
  return raw && !groupLogoBroken.value ? raw : ''
})

const groupLogoFrameClass = computed(() => {
  const bg = groupsStore.activeGroup?.logo_bg || 'none'
  if (bg === 'light') {
    return 'h-8 w-8 shrink-0 rounded-lg bg-white border border-slate-200/90 p-1 shadow-sm flex items-center justify-center'
  }
  if (bg === 'dark') {
    return 'h-8 w-8 shrink-0 rounded-lg bg-slate-900 border border-slate-700/90 p-1 shadow-sm flex items-center justify-center'
  }
  return 'h-7 w-7 shrink-0 rounded-lg flex items-center justify-center'
})

watch(
  () => groupsStore.activeGroup?.logo_url,
  () => {
    groupLogoBroken.value = false
  }
)

const userRoleLabel = computed(() => {
  if (auth.isAdmin) return 'Server Admin'
  if (groupsStore.activeGroup?.is_admin) return 'Group Admin'
  return 'Member'
})

const navItems = computed(() => {
  const items = []
  if (groupsStore.hasGroups) {
    items.push(
      { to: '/movies', label: 'Movies', match: '/movies', icon: Home },
      { to: '/picker', label: 'Feature Film', match: '/picker', icon: Dices },
      { to: '/members', label: 'Members', match: '/members', icon: Users },
    )
  }
  items.push(
    {
      to: '/notifications',
      label: 'Notifications',
      match: '/notifications',
      icon: Bell,
      badge: () => notificationsStore.unreadCount,
    },
    { to: '/settings', label: 'Settings', match: '/settings', icon: Settings },
  )
  return items
})

function isNavActive(prefix: string): boolean {
  return route.path === prefix || route.path.startsWith(`${prefix}/`)
}

async function onGroupChange(event: Event) {
  const target = event.target as HTMLSelectElement
  const nextId = Number(target.value)
  if (!Number.isFinite(nextId)) return
  mobileMenuOpen.value = false
  await groupsStore.switchGroup(nextId)
}

async function handleLogout() {
  notificationsStore.reset()
  await auth.logout()
  router.push({ name: 'Login' })
}

watch(
  () => groupsStore.activeGroupId,
  (nextId) => {
    if (nextId && auth.isAuthenticated) {
      membersStore.fetchMembers().catch(() => {})
    }
  }
)

watch(
  () => groupsStore.hasGroups,
  (hasGroups) => {
    if (!auth.isAuthenticated) return
    if (hasGroups && route.name === 'NoGroups') {
      router.replace({ name: 'Movies' })
    } else if (!hasGroups && !route.meta.allowNoGroup) {
      router.replace({ name: 'NoGroups' })
    }
  }
)

function refreshBackgroundState() {
  if (!auth.isAuthenticated) return
  groupsStore.fetchGroups().catch(() => {})
  if (groupsStore.hasGroups) {
    membersStore.fetchMembers().catch(() => {})
  }
  notificationsStore.fetchNotifications().catch(() => {})
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') {
    refreshBackgroundState()
  }
}

onMounted(() => {
  if (groupsStore.hasGroups) {
    membersStore.fetchMembers().catch(() => {})
  }
  notificationsStore.fetchNotifications().catch(() => {})
  document.addEventListener('visibilitychange', handleVisibilityChange)
  pollTimer = window.setInterval(refreshBackgroundState, 60_000)
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
  }
})
</script>
