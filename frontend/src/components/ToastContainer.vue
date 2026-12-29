<template>
  <div class="fixed bottom-5 right-5 z-[100] flex flex-col gap-2 max-w-sm">
    <TransitionGroup name="toast">
      <div
        v-for="toast in toastStore.toasts"
        :key="toast.id"
        class="flex items-center gap-3 rounded-xl border px-4 py-3 text-sm font-medium shadow-xl backdrop-blur-sm"
        :class="toastClasses(toast.type)"
      >
        <span class="flex-1">{{ toast.message }}</span>
        <button
          type="button"
          class="text-current opacity-60 hover:opacity-100"
          @click="toastStore.remove(toast.id)"
        >
          <X class="h-4 w-4" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup lang="ts">
import { X } from 'lucide-vue-next'
import { useToastStore, type ToastItem } from '@/stores/toast'

const toastStore = useToastStore()

function toastClasses(type: ToastItem['type']) {
  if (type === 'success') return 'bg-emerald-950/95 border-emerald-500/40 text-emerald-200'
  if (type === 'error') return 'bg-red-950/95 border-red-500/40 text-red-200'
  return 'bg-navy-800/95 border-navy-600 text-slate-100'
}
</script>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.2s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
