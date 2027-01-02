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
          v-if="auth.user"
          :to="`/members/${auth.user.id}`"
          class="p-1 rounded-full hover:bg-navy-800 transition-colors"
          aria-label="My profile"
          @click="mobileMenuOpen = false"
        >
          <UserAvatar
            :name="auth.user.display_name"
            :color="auth.user.avatar_color"
            size="sm"
          />
        </router-link>
      </div>

      <!-- Center: Logo + Title -->
      <router-link
        to="/movies"
        class="justify-self-center flex items-center gap-2 font-bold text-base sm:text-lg text-white min-w-0 max-w-full"
        @click="mobileMenuOpen = false"
      >
        <img
          v-if="configStore.sidebarLogoUrl"
          :src="configStore.sidebarLogoUrl"
          :alt="configStore.sidebarHeading"
          class="h-8 w-8 shrink-0 rounded-lg object-contain"
        />
        <span v-else class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-500 text-white">
          <Clapperboard class="h-4.5 w-4.5" />
        </span>
        <span class="truncate">{{ configStore.sidebarHeading }}</span>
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

    <!-- Left Sidebar (matches docs/design/concept.png) -->
    <aside
      class="fixed lg:static inset-y-0 left-0 z-50 w-60 shrink-0 bg-navy-900 border-r border-navy-700/70 flex flex-col transition-transform duration-200 lg:translate-x-0"
      :class="mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'"
    >
      <!-- Brand -->
      <div class="px-5 pt-6 pb-5 flex flex-col items-center border-b border-navy-800/80">
        <router-link
          to="/movies"
          class="flex flex-col items-center gap-2 group"
          @click="mobileMenuOpen = false"
        >
          <img
            v-if="configStore.sidebarLogoUrl"
            :src="configStore.sidebarLogoUrl"
            :alt="configStore.sidebarHeading"
            class="h-12 w-12 rounded-xl object-contain shadow-lg"
          />
          <span v-else class="flex h-12 w-12 items-center justify-center rounded-xl bg-brand-500 shadow-lg shadow-brand-500/25 group-hover:bg-brand-600 transition-colors">
            <Clapperboard class="h-7 w-7 text-white" />
          </span>
          <span class="text-xl font-bold tracking-tight text-white">{{ configStore.sidebarHeading }}</span>
        </router-link>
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

      <!-- Users Online -->
      <div class="px-5 py-5 flex-1 overflow-y-auto">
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
            {{ auth.user.is_admin ? 'Admin' : 'Member' }}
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
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Bell, Clapperboard, Dices, Home, LogOut, Menu, Settings, Users, X } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import { useMembersStore } from '@/stores/members'
import { useNotificationsStore } from '@/stores/notifications'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const configStore = useConfigStore()
const membersStore = useMembersStore()
const notificationsStore = useNotificationsStore()

const mobileMenuOpen = ref(false)
let pollTimer: number | null = null

const navItems = [
  { to: '/movies', label: 'Movies', match: '/movies', icon: Home },
  { to: '/picker', label: 'Feature Film', match: '/picker', icon: Dices },
  { to: '/members', label: 'Members', match: '/members', icon: Users },
  {
    to: '/notifications',
    label: 'Notifications',
    match: '/notifications',
    icon: Bell,
    badge: () => notificationsStore.unreadCount,
  },
  { to: '/settings', label: 'Settings', match: '/settings', icon: Settings },
]

function isNavActive(prefix: string): boolean {
  return route.path === prefix || route.path.startsWith(`${prefix}/`)
}

async function handleLogout() {
  notificationsStore.reset()
  await auth.logout()
  router.push({ name: 'Login' })
}

onMounted(() => {
  membersStore.fetchMembers().catch(() => {})
  notificationsStore.fetchNotifications().catch(() => {})
  pollTimer = window.setInterval(() => {
    if (auth.isAuthenticated) {
      membersStore.fetchMembers().catch(() => {})
      notificationsStore.fetchNotifications().catch(() => {})
    }
  }, 60_000)
})

onUnmounted(() => {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
  }
})
</script>
