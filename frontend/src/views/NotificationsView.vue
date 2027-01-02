<template>
  <div class="max-w-2xl space-y-6">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 class="text-3xl font-bold tracking-tight text-white">Notifications</h1>
        <p class="text-slate-300 mt-1 text-[15px]">
          <span v-if="notificationsStore.unreadCount > 0">
            {{ notificationsStore.unreadCount }} unread
          </span>
          <span v-else>All caught up</span>
        </p>
      </div>

      <div class="flex items-center gap-2">
        <button
          v-if="notificationsStore.unreadCount > 0"
          type="button"
          class="inline-flex items-center gap-1.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 px-3.5 py-2 text-xs font-semibold text-slate-100 transition-colors"
          @click="handleMarkAllRead"
        >
          <CheckCheck class="h-4 w-4" />
          <span>Mark all read</span>
        </button>
        <button
          v-if="notificationsStore.items.length > 0"
          type="button"
          class="inline-flex items-center gap-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:text-white transition-colors"
          @click="handleClearAll"
        >
          <Trash2 class="h-4 w-4" />
          <span>Clear all</span>
        </button>
      </div>
    </div>

    <div
      v-if="notificationsStore.loading && notificationsStore.items.length === 0"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-8 text-center text-sm text-slate-400"
    >
      Loading notifications...
    </div>

    <div
      v-else-if="notificationsStore.items.length === 0"
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-10 text-center space-y-2"
    >
      <Bell class="h-8 w-8 text-slate-500 mx-auto" />
      <div class="text-base font-semibold text-white">No notifications yet</div>
      <p class="text-sm text-slate-400">
        Updates will appear here based on your preferences in
        <router-link to="/settings?section=notifications" class="text-brand-500 hover:underline">
          Settings
        </router-link>.
      </p>
    </div>

    <div v-else class="space-y-2">
      <button
        v-for="item in notificationsStore.items"
        :key="item.id"
        type="button"
        class="w-full text-left flex items-start gap-3.5 rounded-2xl border p-4 transition-colors"
        :class="item.is_read
          ? 'bg-navy-900/60 border-navy-800 hover:bg-navy-850'
          : 'bg-navy-850 border-brand-500/40 hover:bg-navy-800'"
        @click="openNotification(item)"
      >
        <div class="relative shrink-0 mt-0.5">
          <UserAvatar
            v-if="item.actor"
            :name="item.actor.display_name"
            :color="item.actor.avatar_color"
            size="sm"
          />
          <span
            v-else
            class="flex h-8 w-8 items-center justify-center rounded-full bg-brand-500/20 text-brand-400"
          >
            <component :is="iconForType(item.type)" class="h-4 w-4" />
          </span>
          <span
            v-if="!item.is_read"
            class="absolute -top-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-brand-400 ring-2 ring-navy-850"
          />
        </div>

        <div class="flex-1 min-w-0">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <span class="text-sm font-semibold text-white truncate">{{ item.title }}</span>
              <span
                v-if="item.group_name && groupsStore.hasMultipleGroups"
                class="px-1.5 py-0.5 rounded bg-navy-800 border border-navy-700 text-[10px] font-medium text-slate-300 shrink-0"
              >
                {{ item.group_name }}
              </span>
            </div>
            <span class="text-[11px] text-slate-400 shrink-0">{{ formatRelative(item.created_at) }}</span>
          </div>
          <p class="text-sm text-slate-300 mt-0.5 break-words">{{ item.body }}</p>
        </div>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Bell, CheckCheck, Clapperboard, MessageSquare, Star, Trash2, UserPlus } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { extractApiError } from '@/services/api'
import { useGroupsStore } from '@/stores/groups'
import { useNotificationsStore } from '@/stores/notifications'
import { useToastStore } from '@/stores/toast'
import type { NotificationItem } from '@/types'

const router = useRouter()
const groupsStore = useGroupsStore()
const notificationsStore = useNotificationsStore()
const toast = useToastStore()

function iconForType(type: string) {
  if (type === 'new_movie') return Clapperboard
  if (type === 'new_rating') return Star
  if (type === 'new_review') return MessageSquare
  if (type === 'group_invite') return UserPlus
  return Bell
}

function formatRelative(iso: string): string {
  const normalized = iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`
  const diffMs = Date.now() - new Date(normalized).getTime()
  const mins = Math.floor(diffMs / 60_000)
  if (mins < 1) return 'Just now'
  if (mins < 60) return `${mins}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days}d ago`
  return new Date(normalized).toLocaleDateString()
}

async function openNotification(item: NotificationItem) {
  if (!item.is_read) {
    await notificationsStore.markRead(item.id)
  }
  if (
    item.group_id &&
    groupsStore.groups.some((g) => g.id === item.group_id) &&
    groupsStore.activeGroupId !== item.group_id
  ) {
    groupsStore.setActiveGroup(item.group_id)
  }
  router.push(item.link || '/movies')
}

async function handleMarkAllRead() {
  try {
    await notificationsStore.markAllRead()
    toast.success('All notifications marked as read')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to mark notifications as read'))
  }
}

async function handleClearAll() {
  try {
    await notificationsStore.clearAll()
    toast.success('Notifications cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear notifications'))
  }
}

onMounted(() => {
  notificationsStore.fetchNotifications().catch(() => {})
})
</script>
