import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'

const routes: RouteRecordRaw[] = [
  {
    path: '/setup',
    name: 'Setup',
    component: () => import('@/views/SetupView.vue'),
    meta: { guestOnly: true },
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guestOnly: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/RegisterView.vue'),
  },
  {
    path: '/reset-password',
    name: 'ResetPassword',
    component: () => import('@/views/ResetPasswordView.vue'),
    meta: { guestOnly: true },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/movies' },
      {
        path: 'no-groups',
        name: 'NoGroups',
        component: () => import('@/views/NoGroupsView.vue'),
        meta: { allowNoGroup: true },
      },
      {
        path: 'movies',
        name: 'Movies',
        component: () => import('@/views/MoviesView.vue'),
      },
      {
        path: 'movies/:movieId',
        name: 'MovieDetail',
        component: () => import('@/views/MovieDetailView.vue'),
      },
      {
        path: 'picker',
        name: 'Picker',
        component: () => import('@/views/PickerView.vue'),
      },
      {
        path: 'members',
        name: 'Members',
        component: () => import('@/views/MembersView.vue'),
      },
      {
        path: 'members/:userId',
        name: 'MemberProfile',
        component: () => import('@/views/UserProfileView.vue'),
      },
      {
        path: 'notifications',
        name: 'Notifications',
        component: () => import('@/views/NotificationsView.vue'),
        meta: { allowNoGroup: true },
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/SettingsView.vue'),
        meta: { allowNoGroup: true },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/movies' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.initialized) {
    await auth.init()
  }

  // First-run redirect: if no users exist yet, guide straight to /setup
  if (!auth.isAuthenticated) {
    if (auth.hasUsers === false && to.name !== 'Setup') {
      return { name: 'Setup' }
    }
    if (auth.hasUsers !== false && to.name === 'Setup') {
      return { name: 'Login' }
    }
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'Login', query: to.fullPath !== '/' ? { redirect: to.fullPath } : undefined }
  }
  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: 'Movies' }
  }

  if (auth.isAuthenticated) {
    const groupsStore = useGroupsStore()
    if (!groupsStore.loaded) {
      try {
        await groupsStore.fetchGroups()
      } catch {
        // Ignore transient errors
      }
    }

    // Handle deep-link ?group=<id> (e.g. from web/PWA/Android notifications)
    const rawGroup = to.query.group
    const groupParam = Array.isArray(rawGroup) ? rawGroup[0] : rawGroup
    if (groupParam) {
      const targetGroupId = Number(groupParam)
      if (
        Number.isInteger(targetGroupId) &&
        targetGroupId > 0 &&
        groupsStore.groups.some((g) => g.id === targetGroupId) &&
        groupsStore.activeGroupId !== targetGroupId
      ) {
        groupsStore.setActiveGroup(targetGroupId)
      }
    }

    if (!groupsStore.hasGroups && !to.meta.allowNoGroup && to.name !== 'Register') {
      return { name: 'NoGroups' }
    }
    if (groupsStore.hasGroups && to.name === 'NoGroups') {
      return { name: 'Movies' }
    }
  }

  return true
})

export default router
