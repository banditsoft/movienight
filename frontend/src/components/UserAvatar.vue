<template>
  <div
    class="inline-flex shrink-0 items-center justify-center rounded-full font-semibold text-white select-none"
    :class="sizeClasses"
    :style="{ backgroundColor: color || '#3b82f6' }"
    :title="name"
  >
    {{ initials }}
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { getInitials } from '@/utils/avatar'

const props = withDefaults(
  defineProps<{
    name: string
    color?: string
    size?: 'xs' | 'sm' | 'md' | 'lg'
  }>(),
  {
    color: '#3b82f6',
    size: 'sm',
  }
)

const initials = computed(() => getInitials(props.name))

const sizeClasses = computed(() => {
  switch (props.size) {
    case 'xs':
      return 'h-6 w-6 text-[10px]'
    case 'md':
      return 'h-10 w-10 text-sm'
    case 'lg':
      return 'h-16 w-16 text-xl'
    case 'sm':
    default:
      return 'h-8 w-8 text-xs'
  }
})
</script>
