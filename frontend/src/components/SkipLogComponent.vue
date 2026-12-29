<template>
  <div class="bg-gray-750 rounded-lg p-3 hover:bg-gray-700 transition-colors border-l-4 border-red-500">
    <div class="flex justify-between items-start mb-2">
      <div class="flex-1 min-w-0">
        <span class="text-white font-medium truncate" :title="skip.title">{{ skip.title || 'Unknown' }}</span>
        <span v-if="skipped_at" class="ml-2 text-xs text-red-400">Skipped</span>
      </div>
      
      <!-- Meta info -->
      <div class="flex items-center gap-3 text-sm text-gray-400 flex-shrink-0">
        <template v-if="skipped_at && created_at && skipped_at !== created_at">
          <span class="text-xs">Skipped {{ formatRelativeTime(skipped_at) }}</span>
        </template>
        <span v-else-if="created_at" class="text-xs">{{ formatDate(created_at) }}</span>
      </div>
    </div>
    
    <!-- Additional details -->
    <div class="mt-2 pt-2 border-t border-gray-700 flex gap-4 text-xs text-gray-500 font-mono">
      <span>ID: {{ skip.id }}</span>
      <span v-if="skip.user_id !== null">User ID: {{ skip.user_id }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

// Props
const props = defineProps({
  skip: {
    type: Object,
    required: true,
  },
})

function formatDate(dateString): string {
  if (!dateString) return 'Unknown date'
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

function formatRelativeTime(timestamp): string {
  if (!timestamp) return ''
  const now = new Date()
  const target = new Date(timestamp)
  const diffTime = Math.abs(now.getTime() - target.getTime())
  const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
  
  if (diffDays < 1) return 'today'
  if (diffDays < 7) return `${diffDays}d ago`
  if (diffDays < 30) return `${Math.ceil(diffDays / 7)}w ago`
  return formatDate(timestamp)
}

</script>
