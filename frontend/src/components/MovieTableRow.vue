<template>
  <tr
    class="border-b border-navy-700/60 last:border-b-0 hover:bg-navy-800/45 transition-colors cursor-pointer group"
    @click="$emit('open', movie.id)"
  >
    <!-- Movie (poster thumb + title + year) -->
    <td class="px-5 py-3">
      <div class="flex items-center gap-4 min-w-[200px]">
        <div class="h-12 w-10 shrink-0 rounded-md overflow-hidden bg-navy-800 border border-navy-700/60 flex items-center justify-center">
          <img
            v-if="movie.poster_url"
            :src="movie.poster_url"
            :alt="movie.title"
            class="h-full w-full object-cover"
            loading="lazy"
          />
          <Film v-else class="h-4 w-4 text-slate-500" />
        </div>
        <div class="min-w-0">
          <div class="text-[15px] font-semibold text-white truncate group-hover:text-brand-500 transition-colors">
            {{ movie.title }}
          </div>
          <div class="text-xs text-slate-400 flex items-center gap-2 mt-0.5">
            <span v-if="movie.release_year">({{ movie.release_year }})</span>
            <span v-if="movie.my_rating !== null" class="text-amber-400 font-medium">
              ★ {{ movie.my_rating }}/10
            </span>
            <span v-else-if="movie.rating_count > 0" class="text-slate-500">
              {{ movie.rating_count }} rated
            </span>
            <span v-if="movie.my_skipped" class="text-rose-400">Skipped</span>
          </div>
        </div>
      </div>
    </td>

    <!-- Added By -->
    <td class="px-5 py-3 hidden sm:table-cell whitespace-nowrap">
      <div class="flex items-center gap-2.5">
        <UserAvatar
          :name="movie.added_by.display_name"
          :color="movie.added_by.avatar_color"
          size="sm"
        />
        <span class="text-sm text-slate-200">{{ movie.added_by.display_name }}</span>
      </div>
    </td>

    <!-- Watched By -->
    <td class="px-5 py-3 hidden md:table-cell whitespace-nowrap">
      <AvatarGroup :users="movie.watched_by" :max="2" />
    </td>

    <!-- Status (independent per-user toggle) -->
    <td class="px-5 py-3 whitespace-nowrap text-right sm:text-left">
      <button
        type="button"
        class="inline-flex items-center gap-2 rounded-full px-2 py-1 -ml-2 text-sm font-medium transition-colors hover:bg-navy-700/60"
        :class="movie.my_watched ? 'text-slate-100' : 'text-slate-400 hover:text-slate-200'"
        :disabled="toggling"
        @click.stop="$emit('toggle-watch', movie.id)"
      >
        <span
          v-if="movie.my_watched"
          class="inline-flex h-6 w-6 items-center justify-center rounded-full bg-emerald-500 text-navy-950"
        >
          <Check class="h-3.5 w-3.5 stroke-[3]" />
        </span>
        <span
          v-else
          class="inline-flex h-6 w-6 items-center justify-center rounded-full border-2 border-slate-500"
        />
        <span>{{ movie.my_watched ? 'Watched' : 'Not Watched' }}</span>
      </button>
    </td>
  </tr>
</template>

<script setup lang="ts">
import { Check, Film } from 'lucide-vue-next'
import AvatarGroup from '@/components/AvatarGroup.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import type { MovieSummary } from '@/types'

defineProps<{
  movie: MovieSummary
  toggling?: boolean
}>()

defineEmits<{
  (e: 'open', movieId: number): void
  (e: 'toggle-watch', movieId: number): void
}>()
</script>
