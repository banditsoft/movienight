import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, getStoredToken, onUnauthorized, setStoredToken } from '@/services/api'
import type { AuthResponse, User } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(getStoredToken())
  const initialized = ref(false)
  const hasUsers = ref<boolean | null>(null)
  let heartbeatTimer: number | null = null

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const isAdmin = computed(() => Boolean(user.value?.is_admin))

  function startHeartbeat() {
    stopHeartbeat()
    heartbeatTimer = window.setInterval(() => {
      if (token.value) {
        api.post('/auth/heartbeat').catch(() => {
          // Handled by 401 interceptor if token expired
        })
      }
    }, 60_000)
  }

  function stopHeartbeat() {
    if (heartbeatTimer !== null) {
      window.clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
  }

  function setSession(data: AuthResponse) {
    token.value = data.access_token
    user.value = data.user
    hasUsers.value = true
    setStoredToken(data.access_token)
    initialized.value = true
    startHeartbeat()
  }

  function clearSession() {
    stopHeartbeat()
    token.value = null
    user.value = null
    setStoredToken(null)
    import('@/stores/groups').then(({ useGroupsStore }) => useGroupsStore().reset())
    import('@/stores/movies').then(({ useMoviesStore }) => useMoviesStore().reset())
    import('@/stores/members').then(({ useMembersStore }) => useMembersStore().reset())
  }

  onUnauthorized(() => {
    clearSession()
    import('@/router').then(({ default: router }) => {
      if (!router.currentRoute.value.meta.guestOnly) {
        router.replace('/login')
      }
    })
  })

  async function checkBootstrapStatus(force = false): Promise<boolean> {
    if (!force && hasUsers.value === true) return true
    try {
      const { data } = await api.get<{ has_users: boolean }>('/auth/bootstrap-status')
      hasUsers.value = data.has_users
      return data.has_users
    } catch {
      return true
    }
  }

  async function init(): Promise<void> {
    if (initialized.value) return
    if (!token.value) {
      await checkBootstrapStatus(true)
      initialized.value = true
      return
    }
    try {
      const { data } = await api.get<User>('/auth/me')
      user.value = data
      hasUsers.value = true
      startHeartbeat()
      const { useGroupsStore } = await import('@/stores/groups')
      await useGroupsStore().fetchGroups()
    } catch {
      clearSession()
      await checkBootstrapStatus(true)
    } finally {
      initialized.value = true
    }
  }

  async function completeSetup(payload: {
    email: string
    display_name: string
    password: string
    group_name?: string
  }): Promise<void> {
    const { data } = await api.post<AuthResponse>('/auth/setup', payload)
    setSession(data)
    const { useGroupsStore } = await import('@/stores/groups')
    await useGroupsStore().fetchGroups(data.joined_group_id ?? null)
  }

  async function login(email: string, password: string, inviteToken?: string): Promise<AuthResponse> {
    const payload: { email: string; password: string; invite_token?: string } = { email, password }
    if (inviteToken && inviteToken.trim()) {
      payload.invite_token = inviteToken.trim()
    }
    const { data } = await api.post<AuthResponse>('/auth/login', payload)
    setSession(data)
    const { useGroupsStore } = await import('@/stores/groups')
    await useGroupsStore().fetchGroups(data.joined_group_id ?? null)
    return data
  }

  async function registerWithInvite(payload: {
    token: string
    display_name: string
    email: string
    password: string
  }): Promise<AuthResponse> {
    const { data } = await api.post<AuthResponse>('/auth/register', payload)
    setSession(data)
    const { useGroupsStore } = await import('@/stores/groups')
    await useGroupsStore().fetchGroups(data.joined_group_id ?? null)
    return data
  }

  async function completePasswordReset(resetToken: string, newPassword: string): Promise<void> {
    const { data } = await api.post<AuthResponse>('/auth/reset-password', {
      token: resetToken,
      new_password: newPassword,
    })
    setSession(data)
    const { useGroupsStore } = await import('@/stores/groups')
    await useGroupsStore().fetchGroups()
  }

  async function logout(): Promise<void> {
    try {
      if (token.value) await api.post('/auth/logout')
    } catch {
      // Ignore network errors on logout
    } finally {
      clearSession()
    }
  }

  function updateLocalUser(updated: User) {
    user.value = updated
  }

  return {
    user,
    token,
    initialized,
    hasUsers,
    isAuthenticated,
    isAdmin,
    init,
    checkBootstrapStatus,
    completeSetup,
    login,
    registerWithInvite,
    completePasswordReset,
    logout,
    clearSession,
    updateLocalUser,
  }
})
