<template>
  <div class="bg-gray-750 rounded-lg p-4 hover:bg-gray-700 transition-colors border-l-4 border-yellow-500">
    <div class="flex justify-between items-start mb-2">
      <div class="flex-1 min-w-0">
        <div class="flex items-center gap-2 mb-1">
          <span class="text-white font-medium truncate" :title="review.title">{{ review.title || 'Unknown' }}</span>
          <span v-if="review.watched_at" class="text-xs text-green-400">✓ Watched</span>
        </div>
        
        <!-- Rating -->
        <div class="flex items-center gap-2">
          <span :class="getRatingColor(review.rating_value)" class="text-xl font-bold">{{ review.rating_value || '?' }} ★</span>
          <span v-if="review.revision_count > 0" class="text-xs text-gray-500">(revised {{ review.revision_count }}x)</span>
        </div>
      </div>
      
      <!-- Meta info -->
      <div class="flex items-center gap-3 text-sm text-gray-400 flex-shrink-0">
        <template v-if="review.created_at && review.updated_at && review.created_at !== review.updated_at">
          <span class="text-xs">Edited {{ formatRelativeTime(review.updated_at) }}</span>
        </template>
        <span v-else-if="review.created_at" class="text-xs">{{ formatDate(review.created_at) }}</span>
      </div>
    </div>
    
    <!-- Comment -->
    <p v-if="review.comment" class="text-gray-300 text-sm italic mb-2">"{{ review.comment }}"</p>
    <p v-else class="text-gray-500 text-xs italic">No comment provided</p>
    
    <!-- Hidden fields -->
    <div class="mt-2 pt-2 border-t border-gray-700 flex gap-4 text-xs text-gray-600 font-mono">
      <span>ID: {{ review.id }}</span>
      <span v-if="review.user_id !== null">User ID: {{ review.user_id }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

// Props
const props = defineProps({
  review: {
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

function getRatingColor(value): string {
  const colors = [
    'text-gray-500',     // No rating
    'text-gray-400',    // 1
    'text-blue-400',    // 2
    'text-green-500',   // 3
    'text-green-600',   // 4
    'text-yellow-400',  // 5
    'text-orange-400',  // 6
    'text-purple-400',  // 7
    'text-pink-400',    // 8
    'text-red-400',     // 9
    'text-brown-500',   // 10
    'text-black'        // Unknown/other
  ]
  const index = value - 1
  return colors[index] || (value >= 8 ? 'text-purple-400' : 'text-gray-400')
}

</script>
