<template>
  <div v-if="users.length > 0" class="flex items-center gap-1.5">
    <div class="flex items-center -space-x-1.5">
      <UserAvatar
        v-for="user in visibleUsers"
        :key="user.id"
        :name="user.display_name"
        :color="user.avatar_color"
        size="sm"
        class="ring-2 ring-navy-850"
      />
    </div>
    <span
      v-if="overflowCount > 0"
      class="text-xs font-medium text-slate-300 pl-0.5"
      :title="overflowTitle"
    >
      +{{ overflowCount }}
    </span>
  </div>
  <span v-else class="text-slate-500 text-sm">—</span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { UserBrief } from '@/types'
import UserAvatar from '@/components/UserAvatar.vue'

const props = withDefaults(
  defineProps<{
    users: UserBrief[]
    max?: number
  }>(),
  {
    max: 3,
  }
)

const visibleUsers = computed(() => props.users.slice(0, props.max))
const overflowCount = computed(() => Math.max(0, props.users.length - props.max))
const overflowTitle = computed(() =>
  props.users
    .slice(props.max)
    .map((u) => u.display_name)
    .join(', ')
)
</script>
