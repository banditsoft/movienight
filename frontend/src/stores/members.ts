import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '@/services/api'
import type { Member } from '@/types'

export const useMembersStore = defineStore('members', () => {
  const members = ref<Member[]>([])
  const loading = ref(false)

  const onlineMembers = computed(() => members.value.filter((m) => m.is_online))
  const onlineCount = computed(() => onlineMembers.value.length)

  async function fetchMembers(): Promise<void> {
    loading.value = true
    try {
      const { data } = await api.get<Member[]>('/members')
      members.value = data
    } finally {
      loading.value = false
    }
  }

  return {
    members,
    loading,
    onlineMembers,
    onlineCount,
    fetchMembers,
  }
})
