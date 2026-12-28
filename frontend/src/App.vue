<template>
  <div class="min-h-screen bg-gray-950 text-white">
    <nav class="border-b border-gray-800 bg-gray-900/50 backdrop-blur sticky top-0 z-50">
      <div class="max-w-6xl mx-auto px-4 py-3 flex justify-between items-center">
        <h1 class="text-xl font-bold text-white">The Fellowship of the Reel</h1>
        <span class="text-green-400 text-sm cursor-pointer hover:underline">Shared list</span>
      </div>
    </nav>

    <main class="max-w-6xl mx-auto p-4">
      <!-- Content will be loaded here -->
      <div class="mt-6">
        <div class="grid grid-cols-3 gap-4 mb-6 bg-gray-800 rounded-lg p-4">
          <div class="text-center">
            <div class="text-2xl font-bold text-white">0</div>
            <div class="text-sm text-gray-400">Movies</div>
          </div>
          <div class="text-center">
            <div class="text-xl font-bold text-red-400">0</div>
            <div class="text-xs text-gray-400">Unwatched by me</div>
          </div>
          <div class="text-center">
            <div class="text-xl font-bold text-green-400">0</div>
            <div class="text-xs text-gray-400">Watched by me</div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<style>
body {
  @apply bg-gray-950 text-white font-sans;
}
</style>
