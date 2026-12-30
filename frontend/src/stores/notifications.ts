import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type { NotificationItem, NotificationListResponse } from '@/types'

export const useNotificationsStore = defineStore('notifications', () => {
  const items = ref<NotificationItem[]>([])
  const unreadCount = ref(0)
  const loading = ref(false)

  async function fetchNotifications(limit = 30) {
    loading.value = true
    try {
      const { data } = await api.get<NotificationListResponse>('/notifications', {
        params: { limit },
      })
      items.value = data.items
      unreadCount.value = data.unread_count
    } finally {
      loading.value = false
    }
  }

  async function markRead(id: number) {
    const target = items.value.find((n) => n.id === id)
    if (!target || target.is_read) return
    target.is_read = true
    unreadCount.value = Math.max(0, unreadCount.value - 1)
    try {
      await api.post(`/notifications/${id}/read`)
    } catch {
      target.is_read = false
      unreadCount.value += 1
    }
  }

  async function markAllRead() {
    if (unreadCount.value === 0) return
    await api.post('/notifications/read-all')
    items.value = items.value.map((n) => ({ ...n, is_read: true }))
    unreadCount.value = 0
  }

  async function clearAll() {
    await api.delete('/notifications')
    items.value = []
    unreadCount.value = 0
  }

  function reset() {
    items.value = []
    unreadCount.value = 0
  }

  return {
    items,
    unreadCount,
    loading,
    fetchNotifications,
    markRead,
    markAllRead,
    clearAll,
    reset,
  }
})
