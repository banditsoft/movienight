import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, getStoredGroupId, onGroupInvalid, setStoredGroupId } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMembersStore } from '@/stores/members'
import { useMoviesStore } from '@/stores/movies'
import { useToastStore } from '@/stores/toast'
import type { GroupCreatePayload, GroupSummary, GroupUpdatePayload } from '@/types'

export const useGroupsStore = defineStore('groups', () => {
  const groups = ref<GroupSummary[]>([])
  const activeGroupId = ref<number | null>(getStoredGroupId())
  const loaded = ref(false)
  const loading = ref(false)
  let handlingInvalid = false

  const activeGroup = computed<GroupSummary | null>(() => {
    if (activeGroupId.value === null) return null
    return groups.value.find((g) => g.id === activeGroupId.value) ?? null
  })

  const hasGroups = computed(() => groups.value.length > 0)
  const hasMultipleGroups = computed(() => groups.value.length > 1)
  const isGroupAdmin = computed(() => {
    const auth = useAuthStore()
    return Boolean(activeGroup.value?.is_admin || auth.isAdmin)
  })

  function setActiveGroup(groupId: number | null) {
    activeGroupId.value = groupId
    setStoredGroupId(groupId)
  }

  async function fetchGroups(preferredGroupId?: number | null): Promise<GroupSummary[]> {
    loading.value = true
    try {
      const { data } = await api.get<GroupSummary[]>('/groups')
      groups.value = data

      if (preferredGroupId && data.some((g) => g.id === preferredGroupId)) {
        setActiveGroup(preferredGroupId)
      } else if (activeGroupId.value !== null && data.some((g) => g.id === activeGroupId.value)) {
        setActiveGroup(activeGroupId.value)
      } else if (data.length > 0) {
        setActiveGroup(data[0].id)
      } else {
        setActiveGroup(null)
      }

      loaded.value = true
      return data
    } finally {
      loading.value = false
    }
  }

  async function switchGroup(groupId: number): Promise<void> {
    if (activeGroupId.value === groupId) return
    if (!groups.value.some((g) => g.id === groupId)) return

    setActiveGroup(groupId)
    const moviesStore = useMoviesStore()
    const membersStore = useMembersStore()
    moviesStore.reset()
    membersStore.reset()
    membersStore.fetchMembers().catch(() => {})

    const { default: router } = await import('@/router')
    const current = router.currentRoute.value
    if (current.name === 'MovieDetail') {
      await router.replace({ name: 'Movies' })
    } else if (current.name === 'MemberProfile') {
      await router.replace({ name: 'Members' })
    } else if (current.name === 'NoGroups') {
      await router.replace({ name: 'Movies' })
    }
  }

  async function createGroup(payload: GroupCreatePayload): Promise<GroupSummary> {
    const { data } = await api.post<GroupSummary>('/groups', payload)
    await fetchGroups(data.is_member ? data.id : undefined)
    return data
  }

  async function updateGroup(groupId: number, payload: GroupUpdatePayload): Promise<GroupSummary> {
    const { data } = await api.put<GroupSummary>(`/groups/${groupId}`, payload)
    groups.value = groups.value.map((g) => (g.id === data.id ? data : g))
    return data
  }

  async function uploadGroupLogo(groupId: number, file: File): Promise<GroupSummary> {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await api.post<GroupSummary>(`/groups/${groupId}/logo`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    groups.value = groups.value.map((g) => (g.id === data.id ? data : g))
    return data
  }

  async function deleteGroupLogo(groupId: number): Promise<GroupSummary> {
    const { data } = await api.delete<GroupSummary>(`/groups/${groupId}/logo`)
    groups.value = groups.value.map((g) => (g.id === data.id ? data : g))
    return data
  }

  async function deleteGroup(groupId: number): Promise<void> {
    await api.delete(`/groups/${groupId}`)
    const wasActive = activeGroupId.value === groupId
    await fetchGroups()
    if (wasActive) {
      const moviesStore = useMoviesStore()
      const membersStore = useMembersStore()
      moviesStore.reset()
      membersStore.reset()
      if (hasGroups.value) {
        membersStore.fetchMembers().catch(() => {})
      }
    }
  }

  function reset() {
    groups.value = []
    loaded.value = false
    setActiveGroup(null)
  }

  onGroupInvalid(async (code) => {
    if (handlingInvalid) return
    handlingInvalid = true
    try {
      const prevId = activeGroupId.value
      const list = await fetchGroups()
      const toast = useToastStore()
      if (list.length === 0) {
        if (code !== 'no_groups') {
          toast.info('That movie group is no longer available.')
        }
        const { default: router } = await import('@/router')
        if (!router.currentRoute.value.meta.allowNoGroup) {
          await router.replace({ name: 'NoGroups' })
        }
      } else if (activeGroupId.value !== prevId) {
        toast.info('Switched to an available movie group.')
        const moviesStore = useMoviesStore()
        const membersStore = useMembersStore()
        moviesStore.reset()
        membersStore.reset()
        membersStore.fetchMembers().catch(() => {})
        const { default: router } = await import('@/router')
        if (router.currentRoute.value.name === 'MovieDetail') {
          await router.replace({ name: 'Movies' })
        } else if (router.currentRoute.value.name === 'MemberProfile') {
          await router.replace({ name: 'Members' })
        }
      }
    } catch {
      // ignore follow-up fetch errors
    } finally {
      handlingInvalid = false
    }
  })

  return {
    groups,
    activeGroupId,
    activeGroup,
    loaded,
    loading,
    hasGroups,
    hasMultipleGroups,
    isGroupAdmin,
    setActiveGroup,
    fetchGroups,
    switchGroup,
    createGroup,
    updateGroup,
    uploadGroupLogo,
    deleteGroupLogo,
    deleteGroup,
    reset,
  }
})
