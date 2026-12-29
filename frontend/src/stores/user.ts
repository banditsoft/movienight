import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface UserInfo {
  id: number
  email: string
  username: string
  display_name: string
  is_active: boolean
  is_admin: boolean
}

export const useUserStore = defineStore('user', () => {
  const userInfo = ref<UserInfo | null>(null)
  const isAuthenticated = ref(false)
  
  async fetchUserInfo(): Promise<void> {
    try {
      // In production, this would require authentication headers
      // For now, we'll simulate with a basic check
      if (localStorage.getItem('is_auth') === 'true') {
        // Would fetch user info from API here
        isAuthenticated.value = true
      }
    } catch (error) {
      console.error('Failed to fetch user info:', error)
    }
  }
  
  logout(): void {
    userInfo.value = null
    isAuthenticated.value = false
    localStorage.removeItem('is_auth')
  }
  
  login(): void {
    isAuthenticated.value = true
    localStorage.setItem('is_auth', 'true')
  }
})
