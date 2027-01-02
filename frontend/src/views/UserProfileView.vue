<template>
  <div class="space-y-6">
    <router-link
      to="/members"
      class="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white transition-colors"
    >
      <ArrowLeft class="h-4 w-4" />
      Back to Members
    </router-link>

    <div v-if="loading" class="py-16 flex justify-center">
      <div class="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <div v-else-if="error" class="rounded-2xl bg-navy-850 border border-navy-700 p-10 text-center">
      <p class="text-rose-300">{{ error }}</p>
    </div>

    <template v-else-if="profile">
      <!-- Member Header -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6">
        <div class="flex flex-col sm:flex-row sm:items-center gap-5">
          <UserAvatar
            :name="profile.member.display_name"
            :color="profile.member.avatar_color"
            size="lg"
          />
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2.5">
              <h1 class="text-2xl font-bold text-white truncate">{{ profile.member.display_name }}</h1>
              <span
                v-if="profile.member.is_online"
                class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 text-xs font-medium"
              >
                <span class="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                Online
              </span>
            </div>
            <p class="text-sm text-slate-400 mt-0.5">
              Joined {{ formatDate(profile.member.created_at) }}
            </p>
          </div>
        </div>

        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 pt-5 border-t border-navy-700/60">
          <div class="rounded-xl bg-navy-900 p-3.5 text-center">
            <div class="text-2xl font-bold text-emerald-400">{{ profile.member.movies_watched }}</div>
            <div class="text-xs text-slate-400">Watched</div>
          </div>
          <div class="rounded-xl bg-navy-900 p-3.5 text-center">
            <div class="text-2xl font-bold text-amber-400">{{ profile.member.ratings_count }}</div>
            <div class="text-xs text-slate-400">Rated</div>
          </div>
          <div class="rounded-xl bg-navy-900 p-3.5 text-center">
            <div class="text-2xl font-bold text-brand-500">{{ profile.member.reviews_count }}</div>
            <div class="text-xs text-slate-400">Reviews</div>
          </div>
          <div class="rounded-xl bg-navy-900 p-3.5 text-center">
            <div class="text-2xl font-bold text-rose-400">{{ profile.member.skips_count }}</div>
            <div class="text-xs text-slate-400">Skipped</div>
          </div>
        </div>
      </section>

      <!-- Ratings (respecting blind-rating rule) -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
        <h2 class="text-lg font-bold text-white">Ratings</h2>
        <div v-if="profile.ratings.length > 0" class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <router-link
            v-for="item in profile.ratings"
            :key="item.movie.id"
            :to="`/movies/${item.movie.id}`"
            class="flex items-center justify-between gap-3 rounded-xl bg-navy-900 border border-navy-700/70 p-3 hover:border-brand-500/50 transition-colors"
          >
            <div class="flex items-center gap-3 min-w-0">
              <div class="h-12 w-9 shrink-0 rounded overflow-hidden bg-navy-800 flex items-center justify-center">
                <img v-if="item.movie.poster_url" :src="item.movie.poster_url" class="h-full w-full object-cover" />
                <Film v-else class="h-4 w-4 text-slate-500" />
              </div>
              <div class="min-w-0">
                <div class="text-sm font-medium text-white truncate">{{ item.movie.title }}</div>
                <div class="text-xs text-slate-500">{{ formatRelativeTime(item.updated_at) }}</div>
              </div>
            </div>
            <span v-if="!item.blind_locked && item.rating_value !== null" class="text-sm font-bold text-amber-400 shrink-0">
              ★ {{ item.rating_value }}/10
            </span>
            <span v-else class="inline-flex items-center gap-1 text-xs text-slate-500 shrink-0">
              <Lock class="h-3.5 w-3.5" />
              Hidden
            </span>
          </router-link>
        </div>
        <p v-else class="text-sm text-slate-400">No ratings yet.</p>
      </section>

      <!-- Reviews -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
        <h2 class="text-lg font-bold text-white">Reviews</h2>
        <div v-if="profile.reviews.length > 0" class="space-y-3">
          <router-link
            v-for="rv in profile.reviews"
            :key="rv.id"
            :to="`/movies/${rv.movie.id}`"
            class="block rounded-xl bg-navy-900 border border-navy-700/70 p-4 hover:border-brand-500/50 transition-colors"
          >
            <div class="flex items-center justify-between gap-2 mb-1">
              <span class="text-sm font-semibold text-white">{{ rv.movie.title }}</span>
              <span class="text-xs text-slate-500">{{ formatRelativeTime(rv.updated_at) }}</span>
            </div>
            <p class="text-sm text-slate-300">{{ rv.review_text }}</p>
          </router-link>
        </div>
        <p v-else class="text-sm text-slate-400">No reviews written yet.</p>
      </section>

      <!-- Skips -->
      <section v-if="profile.skips.length > 0" class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
        <h2 class="text-lg font-bold text-white">Skipped Movies</h2>
        <div class="space-y-2.5">
          <router-link
            v-for="sk in profile.skips"
            :key="sk.id"
            :to="`/movies/${sk.movie.id}`"
            class="block rounded-xl bg-navy-900 border border-navy-700/70 p-3.5 hover:border-rose-500/40 transition-colors"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-sm font-medium text-white">{{ sk.movie.title }}</span>
              <span class="text-xs text-slate-500">{{ formatRelativeTime(sk.skipped_at) }}</span>
            </div>
            <p v-if="sk.reason" class="text-xs text-slate-400 mt-1">"{{ sk.reason }}"</p>
          </router-link>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, Film, Lock } from 'lucide-vue-next'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useGroupsStore } from '@/stores/groups'
import type { MemberProfile } from '@/types'
import { formatDate, formatRelativeTime } from '@/utils/formatDate'

const route = useRoute()
const groupsStore = useGroupsStore()
const profile = ref<MemberProfile | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await api.get<MemberProfile>(`/members/${route.params.userId}`)
    profile.value = data
  } catch (err) {
    error.value = extractApiError(err, 'Failed to load member profile')
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => [route.params.userId, groupsStore.activeGroupId], load)
</script>
