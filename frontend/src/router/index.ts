import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Home',
    component: () => import('../views/HomeView.vue'),
  },
  {
    path: '/movies',
    name: 'Movies',
    component: () => import('../views/MoviesView.vue'),
    children: [
      {
        path: ':movieId',
        name: 'MovieDetail',
        component: () => import('../views/MovieDetailView.vue'),
      },
    ],
  },
  // Member Activity Views (Stage 4 features)
  {
    path: '/activity',
    name: 'ActivityOverview',
    component: () => import('../views/ActivityView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/activity/profile/:userId',
    name: 'UserProfile',
    component: () => import('../views/UserProfileView.vue'),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
