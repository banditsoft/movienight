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

    <!-- Status (read-only indicator + rate nudge) -->
    <td class="px-5 py-3 whitespace-nowrap text-right sm:text-left">
      <div class="inline-flex items-center gap-2">
        <span
          v-if="movie.my_watched"
          class="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 px-2.5 py-1 text-xs font-medium text-emerald-300"
        >
          <Check class="h-3.5 w-3.5 stroke-[2.5]" />
          Watched
        </span>
        <span
          v-else
          class="inline-flex items-center rounded-full bg-navy-800 border border-navy-700/80 px-2.5 py-1 text-xs font-medium text-slate-400"
        >
          Not Watched
        </span>

        <button
          v-if="movie.my_watched && movie.my_rating === null"
          type="button"
          title="Rate & review this movie"
          class="inline-flex items-center gap-1 rounded-full bg-amber-500/15 border border-amber-500/40 px-2.5 py-1 text-xs font-semibold text-amber-300 hover:bg-amber-500/25 hover:text-amber-200 transition-colors"
          @click.stop="$emit('open', movie.id)"
        >
          <Star class="h-3 w-3" />
          Rate
        </button>
      </div>
    </td>
  </tr>
</template>

<script setup lang="ts">
import { Check, Film, Star } from 'lucide-vue-next'
import AvatarGroup from '@/components/AvatarGroup.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import type { MovieSummary } from '@/types'

defineProps<{
  movie: MovieSummary
}>()

defineEmits<{
  (e: 'open', movieId: number): void
}>()
</script>
