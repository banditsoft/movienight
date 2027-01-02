<template>
  <div class="space-y-8">
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
      <div>
        <h1 class="text-3xl font-bold text-white tracking-tight">Feature Film</h1>
        <p class="text-sm text-slate-400 mt-1">
          Nominate movies together and auto-spin when everyone is ready — or do a quick solo pick.
        </p>
      </div>

      <!-- Mode tabs -->
      <div class="inline-flex rounded-xl bg-navy-900 border border-navy-700 p-1 self-start">
        <button
          type="button"
          class="px-4 py-2 rounded-lg text-sm font-semibold transition-colors inline-flex items-center gap-2"
          :class="mode === 'group' ? 'bg-brand-500 text-white shadow' : 'text-slate-400 hover:text-white'"
          @click="mode = 'group'"
        >
          <Users class="h-4 w-4" />
          Group Poll
        </button>
        <button
          type="button"
          class="px-4 py-2 rounded-lg text-sm font-semibold transition-colors inline-flex items-center gap-2"
          :class="mode === 'solo' ? 'bg-brand-500 text-white shadow' : 'text-slate-400 hover:text-white'"
          @click="mode = 'solo'"
        >
          <Shuffle class="h-4 w-4" />
          Solo Spin
        </button>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading && mode === 'group'" class="py-16 flex justify-center">
      <div class="h-8 w-8 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
    </div>

    <!-- ==================== GROUP POLL MODE ==================== -->
    <template v-else-if="mode === 'group'">
      <!-- Active Poll (open or spinning) -->
      <section v-if="activeRound" class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 shadow-xl space-y-6">
        <!-- Poll status bar -->
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-navy-700/70">
          <div class="flex items-center gap-3">
            <span
              class="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold"
              :class="activeRound.status === 'spinning'
                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                : 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'"
            >
              <span
                class="h-2 w-2 rounded-full animate-pulse"
                :class="activeRound.status === 'spinning' ? 'bg-amber-400' : 'bg-emerald-400'"
              />
              {{ activeRound.status === 'spinning' ? 'Spinning now!' : 'Poll Open' }}
            </span>
            <span class="text-xs text-slate-400">
              Started by <strong class="text-slate-200">{{ activeRound.created_by.display_name }}</strong>
              · Up to {{ activeRound.max_nominations }} nomination{{ activeRound.max_nominations === 1 ? '' : 's' }} each
            </span>
          </div>

          <div class="flex items-center gap-2 text-xs">
            <span
              class="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 border"
              :class="wsConnected ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300' : 'border-navy-700 bg-navy-900 text-slate-400'"
            >
              <Wifi v-if="wsConnected" class="h-3.5 w-3.5" />
              <WifiOff v-else class="h-3.5 w-3.5" />
              {{ wsConnected ? 'Live' : 'Syncing' }}
            </span>

            <button
              v-if="activeRound.status === 'open' && !isJoined"
              type="button"
              :disabled="actionBusy"
              class="px-4 py-1.5 rounded-lg bg-brand-500 hover:bg-brand-600 text-white font-semibold disabled:opacity-50"
              @click="joinPoll"
            >
              Join Poll
            </button>
            <button
              v-else-if="activeRound.status === 'open' && isJoined"
              type="button"
              :disabled="actionBusy"
              class="px-3 py-1.5 rounded-lg border border-navy-700 bg-navy-900 text-slate-300 hover:text-white hover:bg-navy-800 disabled:opacity-50"
              @click="leavePoll"
            >
              Leave Poll
            </button>
          </div>
        </div>

        <!-- Projector Stage + Participants/Controls -->
        <div class="space-y-6">
          <!-- Cinema Projector Stage (full width on desktop for projector + screen) -->
          <div class="flex flex-col items-center space-y-2.5">
            <CinemaProjector
              :movie="activeRound.winner_movie"
              :phase="activeRound.status === 'spinning' ? 'playing' : 'idle'"
              :play-trigger="groupPlayTrigger"
              :elapsed-offset-ms="groupElapsedOffsetMs"
              :empty-message="groupEmptyMessage"
            />
            <p class="w-full text-center text-xs text-slate-400">
              <template v-if="activeRound.status === 'spinning'">
                Rolling tonight's feature for everyone at the same time — lights down!
              </template>
              <template v-else-if="activeRound.participants.length < 2">
                Waiting for at least 1 more member to click <strong class="text-slate-200">Join Poll</strong>.
              </template>
              <template v-else-if="activeRound.nominations.length < 2">
                Add at least <strong class="text-slate-200">2 nominations</strong> before rolling.
              </template>
              <template v-else>
                Projector auto-rolls once all
                <strong class="text-slate-200">{{ activeRound.participants.length }}</strong>
                joined members click <strong class="text-slate-200">Ready</strong>.
              </template>
            </p>
          </div>

          <!-- Participants, Ready button, Nominations -->
          <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <!-- Ready button for joined user -->
            <div v-if="activeRound.status === 'open' && isJoined" class="rounded-xl bg-navy-900 border border-navy-700/80 p-4 space-y-2.5">
              <button
                type="button"
                :disabled="actionBusy || (!myParticipant?.ready && myNominations.length < 1)"
                class="w-full py-3 rounded-xl text-sm font-bold transition-all inline-flex items-center justify-center gap-2 disabled:opacity-50"
                :class="myParticipant?.ready
                  ? 'bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 hover:bg-emerald-500/30'
                  : 'bg-brand-500 hover:bg-brand-600 text-white shadow-lg shadow-brand-500/25'"
                @click="toggleReady"
              >
                <CheckCircle2 v-if="myParticipant?.ready" class="h-4.5 w-4.5" />
                <Circle v-else class="h-4.5 w-4.5" />
                {{ myParticipant?.ready ? "You're Ready — Waiting for others" : "I'm Ready to Spin" }}
              </button>
              <p v-if="myNominations.length < 1" class="text-xs text-amber-300 text-center">
                Nominate at least 1 movie below before marking yourself ready.
              </p>
            </div>

            <!-- Participants list -->
            <div class="space-y-2.5">
              <h2 class="text-sm font-semibold text-slate-200 uppercase tracking-wider">
                Participants ({{ activeRound.participants.length }})
              </h2>
              <div class="space-y-2">
                <div
                  v-for="p in activeRound.participants"
                  :key="p.user.id"
                  class="flex items-center justify-between gap-3 rounded-xl bg-navy-900 border border-navy-700/70 px-3.5 py-2.5"
                >
                  <div class="flex items-center gap-2.5 min-w-0">
                    <UserAvatar :name="p.user.display_name" :color="p.user.avatar_color" size="sm" />
                    <div class="min-w-0">
                      <div class="text-sm font-medium text-white truncate">
                        {{ p.user.display_name }}
                        <span v-if="p.user.id === auth.user?.id" class="text-xs text-slate-400">(you)</span>
                      </div>
                      <div class="text-xs text-slate-400">
                        {{ p.nomination_count }} / {{ activeRound.max_nominations }} nominated
                      </div>
                    </div>
                  </div>
                  <span
                    class="shrink-0 inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold"
                    :class="p.ready
                      ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                      : 'bg-navy-800 text-slate-400 border border-navy-700'"
                  >
                    <Check v-if="p.ready" class="h-3.5 w-3.5" />
                    {{ p.ready ? 'Ready' : 'Picking' }}
                  </span>
                </div>
              </div>
            </div>

            <!-- Current Nominations -->
            <div class="space-y-2.5">
              <h2 class="text-sm font-semibold text-slate-200 uppercase tracking-wider">
                Nominated Features ({{ activeRound.nominations.length }})
              </h2>
              <div v-if="activeRound.nominations.length > 0" class="space-y-2 max-h-56 overflow-y-auto pr-1">
                <div
                  v-for="(nom, idx) in activeRound.nominations"
                  :key="nom.id"
                  class="flex items-center gap-3 rounded-xl bg-navy-900 border border-navy-700/70 px-3 py-2"
                >
                  <span
                    class="h-3 w-3 rounded-full shrink-0"
                    :style="{ backgroundColor: slicePalette[idx % slicePalette.length] }"
                  />
                  <div class="h-10 w-7 shrink-0 rounded overflow-hidden bg-navy-800 flex items-center justify-center">
                    <img v-if="nom.movie.poster_url" :src="nom.movie.poster_url" :alt="nom.movie.title" class="h-full w-full object-cover" />
                    <Film v-else class="h-3.5 w-3.5 text-slate-500" />
                  </div>
                  <div class="flex-1 min-w-0">
                    <div class="text-sm font-medium text-white truncate">
                      {{ nom.movie.title }}
                      <span v-if="nom.movie.release_year" class="text-xs text-slate-400">({{ nom.movie.release_year }})</span>
                    </div>
                    <div class="text-xs text-slate-400 truncate">Nominated by {{ nom.user.display_name }}</div>
                  </div>
                  <button
                    v-if="activeRound.status === 'open' && nom.user.id === auth.user?.id"
                    type="button"
                    class="p-1.5 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-navy-800"
                    title="Remove nomination"
                    @click="removeNomination(nom.id)"
                  >
                    <X class="h-4 w-4" />
                  </button>
                </div>
              </div>
              <p v-else class="text-sm text-slate-400">No movies nominated yet.</p>
            </div>
          </div>
        </div>

        <!-- Movie Selector to Nominate (shown only when joined & open & under limit) -->
        <div
          v-if="activeRound.status === 'open' && isJoined && myNominations.length < activeRound.max_nominations"
          class="pt-5 border-t border-navy-700/70 space-y-3"
        >
          <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <h3 class="text-base font-bold text-white">Nominate a Movie</h3>
            <label class="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input v-model="includeWatchedNominate" type="checkbox" class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500" />
              Include movies I've watched
            </label>
          </div>
          <div class="relative max-w-md">
            <Search class="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              v-model="nominateSearch"
              type="text"
              placeholder="Search watchlist..."
              class="w-full rounded-xl bg-navy-900 border border-navy-700 pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div v-if="loadingCatalog" class="py-6 text-sm text-slate-400">Loading movies...</div>
          <div v-else-if="nominateCandidates.length > 0" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 max-h-64 overflow-y-auto pr-1">
            <button
              v-for="movie in nominateCandidates"
              :key="movie.id"
              type="button"
              :disabled="actionBusy"
              class="flex items-center gap-3 p-2.5 rounded-xl bg-navy-900 border border-navy-700/70 hover:border-brand-500/70 hover:bg-navy-800 text-left transition-colors disabled:opacity-50"
              @click="nominateMovie(movie.id)"
            >
              <div class="h-12 w-8 shrink-0 rounded overflow-hidden bg-navy-800 flex items-center justify-center">
                <img v-if="movie.poster_url" :src="movie.poster_url" :alt="movie.title" class="h-full w-full object-cover" />
                <Film v-else class="h-3.5 w-3.5 text-slate-500" />
              </div>
              <div class="flex-1 min-w-0">
                <div class="text-sm font-medium text-white truncate">{{ movie.title }}</div>
                <div class="text-xs text-slate-400 flex items-center gap-2">
                  <span v-if="movie.release_year">{{ movie.release_year }}</span>
                  <span v-if="movie.runtime">{{ movie.runtime }}m</span>
                </div>
              </div>
              <Plus class="h-4 w-4 text-brand-400 shrink-0" />
            </button>
          </div>
          <p v-else class="text-sm text-slate-400">No matching movies found.</p>
        </div>
      </section>

      <!-- No active poll: Last Group Winner + Start New Poll -->
      <section v-else class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 shadow-xl space-y-6">
        <!-- Last Winner Banner -->
        <div v-if="lastWinner && lastWinner.winner_movie" class="flex flex-col md:flex-row gap-6 items-center md:items-start">
          <router-link
            :to="`/movies/${lastWinner.winner_movie.id}`"
            class="w-36 sm:w-44 shrink-0 aspect-[2/3] rounded-xl overflow-hidden bg-navy-800 border border-amber-500/40 shadow-lg flex items-center justify-center hover:opacity-90 transition-opacity"
          >
            <img
              v-if="lastWinner.winner_movie.poster_url"
              :src="lastWinner.winner_movie.poster_url"
              :alt="lastWinner.winner_movie.title"
              class="h-full w-full object-cover"
            />
            <Film v-else class="h-8 w-8 text-slate-500" />
          </router-link>

          <div class="flex-1 text-center md:text-left space-y-3">
            <div class="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 border border-amber-500/35 px-3 py-1 text-xs font-semibold text-amber-300">
              <Trophy class="h-3.5 w-3.5" />
              Last Group Pick
            </div>
            <h2 class="text-2xl sm:text-3xl font-bold text-white">
              {{ lastWinner.winner_movie.title }}
              <span v-if="lastWinner.winner_movie.release_year" class="text-slate-400 font-normal">
                ({{ lastWinner.winner_movie.release_year }})
              </span>
            </h2>
            <p class="text-sm text-slate-400">
              <template v-if="lastWinner.winner_nominated_by">
                Nominated by <strong class="text-slate-200">{{ lastWinner.winner_nominated_by.display_name }}</strong>
                ·
              </template>
              Picked {{ formatRelativeTime(lastWinner.completed_at || lastWinner.created_at) }}
              <template v-if="lastWinner.nominations.length">
                from {{ lastWinner.nominations.length }} nominations
              </template>
            </p>
            <div class="flex flex-wrap items-center justify-center md:justify-start gap-3 pt-2">
              <router-link
                :to="`/movies/${lastWinner.winner_movie.id}`"
                class="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 bg-navy-800 border border-navy-700 text-sm font-medium text-white hover:bg-navy-750"
              >
                View Movie
              </router-link>
            </div>
          </div>
        </div>

        <div v-else class="text-center py-8 space-y-2">
          <Dices class="h-10 w-10 text-slate-500 mx-auto" />
          <h2 class="text-xl font-bold text-white">No Group Pick Yet</h2>
          <p class="text-sm text-slate-400">
            Start a group poll when at least 2 members are online to spin together.
          </p>
        </div>

        <!-- Start New Poll Action -->
        <div class="pt-5 border-t border-navy-700/70 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div class="flex items-center gap-2 text-sm text-slate-300">
            <span
              class="h-2.5 w-2.5 rounded-full"
              :class="onlineCount >= 2 ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]' : 'bg-slate-500'"
            />
            <span>{{ onlineCount }} member{{ onlineCount === 1 ? '' : 's' }} currently online</span>
            <span v-if="onlineCount < 2" class="text-xs text-amber-300 ml-1">
              (Need at least 2 online to start a group poll)
            </span>
          </div>

          <button
            type="button"
            :disabled="!canStartPoll || actionBusy"
            class="inline-flex items-center justify-center gap-2 rounded-xl px-5 py-2.5 bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold shadow-lg shadow-brand-500/20 disabled:opacity-50 disabled:cursor-not-allowed"
            @click="startPoll"
          >
            <Play class="h-4 w-4" />
            Start New Group Poll
          </button>
        </div>
      </section>

      <!-- Previously Featured -->
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
        <div class="flex items-center justify-between gap-2">
          <div>
            <h2 class="text-lg font-bold text-white">Previously Featured</h2>
            <p class="text-xs text-slate-400">Movies previously revealed by the group projector.</p>
          </div>
          <span class="text-xs text-slate-400">{{ history.length }} pick{{ history.length === 1 ? '' : 's' }}</span>
        </div>

        <div v-if="history.length > 0" class="divide-y divide-navy-800">
          <div
            v-for="entry in history"
            :key="entry.id"
            class="py-3 flex items-center gap-3.5"
          >
            <router-link
              :to="`/movies/${entry.movie.id}`"
              class="h-14 w-10 shrink-0 rounded-md overflow-hidden bg-navy-800 flex items-center justify-center"
            >
              <img v-if="entry.movie.poster_url" :src="entry.movie.poster_url" :alt="entry.movie.title" class="h-full w-full object-cover" />
              <Film v-else class="h-4 w-4 text-slate-500" />
            </router-link>

            <div class="flex-1 min-w-0">
              <router-link :to="`/movies/${entry.movie.id}`" class="text-sm font-semibold text-white hover:text-brand-400 truncate block">
                {{ entry.movie.title }}
                <span v-if="entry.movie.release_year" class="text-slate-400 font-normal">({{ entry.movie.release_year }})</span>
              </router-link>
              <div class="text-xs text-slate-400 mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5">
                <span v-if="entry.nominated_by">Nominated by {{ entry.nominated_by.display_name }}</span>
                <span v-if="entry.nominated_by">·</span>
                <span>{{ formatDate(entry.picked_at) }}</span>
                <span>·</span>
                <span>{{ entry.nomination_count }} nominees</span>
              </div>
            </div>

            <button
              v-if="groupsStore.isGroupAdmin"
              type="button"
              class="p-2 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-navy-800"
              title="Remove history entry (Admin)"
              @click="deleteHistoryEntry(entry.id, entry.movie.title)"
            >
              <Trash2 class="h-4 w-4" />
            </button>
          </div>
        </div>
        <p v-else class="text-sm text-slate-400">No group picks recorded yet.</p>
      </section>
    </template>

    <!-- ==================== SOLO SPIN MODE ==================== -->
    <template v-else>
      <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 shadow-xl space-y-6">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 pb-4 border-b border-navy-700/70">
          <div>
            <h2 class="text-lg font-bold text-white">Solo Quick Spin</h2>
            <p class="text-xs text-slate-400">
              Just for you — never changes the last group pick or group history.
            </p>
          </div>
          <span
            class="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold border self-start sm:self-auto"
            :class="soloPool.length === 0
              ? 'bg-rose-500/15 border-rose-500/40 text-rose-300'
              : soloPool.length <= 2
                ? 'bg-amber-500/15 border-amber-500/40 text-amber-300'
                : 'bg-navy-900 border-navy-700 text-slate-200'"
          >
            <Film class="h-3.5 w-3.5" />
            {{ soloPool.length }} reel{{ soloPool.length === 1 ? '' : 's' }} queued
          </span>
        </div>

        <!-- Solo filters -->
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label class="flex items-center gap-2 rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-slate-200 cursor-pointer">
            <input v-model="soloUnwatchedOnly" type="checkbox" class="rounded border-navy-600 bg-navy-850 text-brand-500 focus:ring-brand-500" />
            Unwatched by me only
          </label>
          <select
            v-model="soloGenre"
            class="rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="">All genres</option>
            <option v-for="genre in availableGenres" :key="genre" :value="genre">{{ genre }}</option>
          </select>
          <select
            v-model.number="soloMaxRuntime"
            class="rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option :value="0">Any runtime</option>
            <option :value="100">≤ 100 min</option>
            <option :value="120">≤ 120 min</option>
            <option :value="150">≤ 150 min</option>
          </select>
        </div>

        <div class="space-y-5">
          <CinemaProjector
            :movie="soloWinner"
            :phase="soloPhase"
            :play-trigger="soloPlayTrigger"
            :empty-message="soloPool.length === 0
              ? 'No reels matching filters'
              : `${soloPool.length} reel${soloPool.length === 1 ? '' : 's'} queued`"
            @revealed="onSoloRevealed"
          />

          <div class="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              :disabled="soloPool.length === 0 || soloPlaying"
              class="inline-flex items-center gap-2 rounded-xl px-5 py-2.5 bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
              @click="rollSoloFeature"
            >
              <Play class="h-4 w-4" />
              {{ soloPlaying ? 'Rolling...' : 'Roll Feature' }}
            </button>
            <button
              type="button"
              :disabled="soloPool.length === 0 || soloPlaying"
              class="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 bg-navy-900 border border-navy-700 text-slate-200 hover:text-white hover:bg-navy-800 text-sm font-medium disabled:opacity-50"
              @click="quickSoloPick"
            >
              <Shuffle class="h-4 w-4" />
              Quick Pick
            </button>
          </div>

          <div v-if="soloWinner && !soloPlaying" class="rounded-2xl bg-navy-900 border border-amber-500/35 p-5 flex gap-4 items-start">
            <div class="w-24 shrink-0 aspect-[2/3] rounded-lg overflow-hidden bg-navy-800 flex items-center justify-center">
              <img v-if="soloWinner.poster_url" :src="soloWinner.poster_url" :alt="soloWinner.title" class="h-full w-full object-cover" />
              <Film v-else class="h-6 w-6 text-slate-500" />
            </div>
            <div class="flex-1 min-w-0 space-y-2">
              <div class="inline-flex items-center gap-1 text-xs font-semibold text-amber-300">
                <Trophy class="h-3.5 w-3.5" />
                Your Pick
              </div>
              <h3 class="text-xl font-bold text-white leading-tight">
                {{ soloWinner.title }}
                <span v-if="soloWinner.release_year" class="text-slate-400 font-normal">({{ soloWinner.release_year }})</span>
              </h3>
              <div class="text-xs text-slate-400 flex flex-wrap gap-2">
                <span v-if="soloWinner.runtime">{{ soloWinner.runtime }}m</span>
                <span v-if="soloWinner.genres.length">{{ soloWinner.genres.slice(0, 3).join(', ') }}</span>
              </div>
              <div class="pt-2 flex flex-wrap gap-2">
                <router-link
                  :to="`/movies/${soloWinner.id}`"
                  class="px-3.5 py-1.5 rounded-lg bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold"
                >
                  Open Movie
                </router-link>
                <button
                  type="button"
                  class="px-3.5 py-1.5 rounded-lg border border-navy-700 text-slate-300 hover:text-white text-xs"
                  @click="rollSoloFeature"
                >
                  Roll Again
                </button>
              </div>
            </div>
          </div>
          <div v-else class="rounded-2xl bg-navy-900 border border-navy-700/70 p-6 text-center text-sm text-slate-400">
            {{ soloPlaying ? 'Cueing up your feature...' : 'Hit Roll Feature for the full cinema countdown, or Quick Pick for an instant reveal.' }}
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import {
  Check,
  CheckCircle2,
  Circle,
  Dices,
  Film,
  Play,
  Plus,
  Search,
  Shuffle,
  Trash2,
  Trophy,
  Users,
  Wifi,
  WifiOff,
  X,
} from 'lucide-vue-next'
import CinemaProjector from '@/components/CinemaProjector.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useGroupsStore } from '@/stores/groups'
import { useToastStore } from '@/stores/toast'
import type { MovieListResponse, MovieSummary, PickerStateResponse } from '@/types'
import { formatRelativeTime } from '@/utils/formatDate'

const auth = useAuthStore()
const groupsStore = useGroupsStore()
const toast = useToastStore()

const slicePalette = [
  '#7c3aed',
  '#2563eb',
  '#0891b2',
  '#059669',
  '#d97706',
  '#db2777',
  '#4f46e5',
  '#dc2626',
  '#0d9488',
  '#9333ea',
]

const mode = ref<'group' | 'solo'>('group')
const loading = ref(true)
const actionBusy = ref(false)
const pickerState = ref<PickerStateResponse | null>(null)

// WebSocket state
const wsConnected = ref(false)
let ws: WebSocket | null = null
let reconnectTimer: number | null = null
let pingTimer: number | null = null
let finalizeTimer: number | null = null
let fallbackPollTimer: number | null = null
let unmounted = false

// Projector playback state for group poll
const groupPlayTrigger = ref(0)
const groupElapsedOffsetMs = ref(0)
let lastSpunRoundId: number | null = null

// Shared movies catalog (for nominating and solo mode)
const catalog = ref<MovieSummary[]>([])
const loadingCatalog = ref(false)
const nominateSearch = ref('')
const includeWatchedNominate = ref(false)

// Solo mode state
const soloUnwatchedOnly = ref(true)
const soloGenre = ref('')
const soloMaxRuntime = ref(0)
const soloWinner = ref<MovieSummary | null>(null)
const soloPlayTrigger = ref(0)
const soloPlaying = ref(false)
const soloPhase = ref<'idle' | 'playing' | 'revealed'>('idle')

const activeRound = computed(() => pickerState.value?.active_round || null)
const lastWinner = computed(() => pickerState.value?.last_completed_round || null)
const history = computed(() => pickerState.value?.history || [])
const onlineCount = computed(() => pickerState.value?.online_count ?? 0)
const canStartPoll = computed(() => pickerState.value?.can_start_poll ?? false)

const myParticipant = computed(() => {
  if (!activeRound.value || !auth.user) return null
  return activeRound.value.participants.find((p) => p.user.id === auth.user?.id) || null
})
const isJoined = computed(() => Boolean(myParticipant.value))

const myNominations = computed(() => {
  if (!activeRound.value || !auth.user) return []
  return activeRound.value.nominations.filter((n) => n.user.id === auth.user?.id)
})

const groupEmptyMessage = computed(() => {
  if (!activeRound.value) return 'Waiting to roll'
  const n = activeRound.value.nominations.length
  if (n === 0) return 'Waiting for nominations...'
  return `${n} feature${n === 1 ? '' : 's'} nominated`
})

const nominateCandidates = computed(() => {
  const q = nominateSearch.value.trim().toLowerCase()
  const myMovieIds = new Set(myNominations.value.map((n) => n.movie.id))
  return catalog.value
    .filter((m) => !myMovieIds.has(m.id))
    .filter((m) => includeWatchedNominate.value || !m.my_watched)
    .filter((m) => !q || m.title.toLowerCase().includes(q))
    .slice(0, 30)
})

const availableGenres = computed(() => {
  const set = new Set<string>()
  for (const m of catalog.value) {
    for (const g of m.genres) set.add(g)
  }
  return Array.from(set).sort()
})

const soloPool = computed(() =>
  catalog.value.filter((m) => {
    if (soloUnwatchedOnly.value && m.my_watched) return false
    if (soloGenre.value && !m.genres.includes(soloGenre.value)) return false
    if (soloMaxRuntime.value > 0 && (m.runtime === null || m.runtime > soloMaxRuntime.value)) return false
    return true
  })
)

function formatDate(iso: string): string {
  const d = new Date(iso.endsWith('Z') ? iso : `${iso}Z`)
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
}

function applyState(state: PickerStateResponse) {
  pickerState.value = state
  const rnd = state.active_round

  if (rnd && rnd.status === 'spinning' && rnd.winner_movie && lastSpunRoundId !== rnd.id) {
    lastSpunRoundId = rnd.id
    let elapsedOffset = 0
    let remaining = rnd.spin_duration_ms
    if (rnd.spin_started_at) {
      const startedMs = new Date(
        rnd.spin_started_at.endsWith('Z') ? rnd.spin_started_at : `${rnd.spin_started_at}Z`
      ).getTime()
      const serverMs = new Date(
        state.server_time.endsWith('Z') ? state.server_time : `${state.server_time}Z`
      ).getTime()
      elapsedOffset = Math.max(0, serverMs - startedMs)
      remaining = Math.max(400, rnd.spin_duration_ms - elapsedOffset)
    }
    groupElapsedOffsetMs.value = elapsedOffset
    groupPlayTrigger.value += 1

    if (finalizeTimer) window.clearTimeout(finalizeTimer)
    // Wait until focus pull completes (~1.9s after pre-reveal blackout) before switching to completed hero card
    finalizeTimer = window.setTimeout(() => {
      void fetchState()
    }, remaining + 2200)
  } else if (!rnd) {
    lastSpunRoundId = null
  }
}

async function fetchState() {
  try {
    const { data } = await api.get<PickerStateResponse>('/picker/state')
    applyState(data)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to load picker state'))
  } finally {
    loading.value = false
  }
}

async function loadCatalog() {
  loadingCatalog.value = true
  try {
    const all: MovieSummary[] = []
    let page = 1
    let totalPages = 1
    while (page <= totalPages && page <= 10) {
      const { data } = await api.get<MovieListResponse>('/movies', {
        params: { page, page_size: 100, status: 'all' },
      })
      all.push(...data.items)
      totalPages = data.total_pages
      page += 1
    }
    catalog.value = all
  } catch {
    // Non-fatal
  } finally {
    loadingCatalog.value = false
  }
}

function disconnectWebSocket() {
  if (reconnectTimer) {
    window.clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
  if (pingTimer) {
    window.clearInterval(pingTimer)
    pingTimer = null
  }
  if (ws) {
    const old = ws
    ws = null
    old.onclose = null
    old.onerror = null
    old.onmessage = null
    old.close()
  }
  wsConnected.value = false
}

function connectWebSocket() {
  if (unmounted || !auth.token || !groupsStore.activeGroupId) return
  disconnectWebSocket()
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const url = `${proto}//${window.location.host}/api/picker/ws?token=${encodeURIComponent(auth.token)}&group_id=${groupsStore.activeGroupId}`
  try {
    ws = new WebSocket(url)
  } catch {
    scheduleReconnect()
    return
  }

  ws.onopen = () => {
    wsConnected.value = true
    void fetchState()
    if (pingTimer) window.clearInterval(pingTimer)
    pingTimer = window.setInterval(() => {
      if (ws?.readyState === WebSocket.OPEN) ws.send('ping')
    }, 25000)
  }

  ws.onmessage = (event) => {
    if (event.data === 'pong') return
    try {
      const payload = JSON.parse(event.data)
      if (payload.type === 'state' && payload.data) {
        applyState(payload.data as PickerStateResponse)
      }
    } catch {
      // ignore malformed messages
    }
  }

  ws.onclose = () => {
    wsConnected.value = false
    if (pingTimer) window.clearInterval(pingTimer)
    scheduleReconnect()
  }

  ws.onerror = () => {
    ws?.close()
  }
}

function scheduleReconnect() {
  if (unmounted || reconnectTimer) return
  reconnectTimer = window.setTimeout(() => {
    reconnectTimer = null
    connectWebSocket()
  }, 3000)
}

async function runAction(fn: () => Promise<{ data: PickerStateResponse }>, errorFallback: string) {
  actionBusy.value = true
  try {
    const { data } = await fn()
    applyState(data)
  } catch (err) {
    toast.error(extractApiError(err, errorFallback))
  } finally {
    actionBusy.value = false
  }
}

const startPoll = () => runAction(() => api.post('/picker/start'), 'Could not start group poll')
const joinPoll = () => runAction(() => api.post('/picker/join'), 'Could not join poll')
const leavePoll = () => runAction(() => api.post('/picker/leave'), 'Could not leave poll')
const nominateMovie = (movieId: number) =>
  runAction(() => api.post('/picker/nominate', { movie_id: movieId }), 'Could not nominate movie')
const removeNomination = (nomId: number) =>
  runAction(() => api.delete(`/picker/nominations/${nomId}`), 'Could not remove nomination')
const toggleReady = () =>
  runAction(
    () => api.post('/picker/ready', { ready: !myParticipant.value?.ready }),
    'Could not update ready status'
  )

async function deleteHistoryEntry(roundId: number, title: string) {
  if (!window.confirm(`Remove "${title}" from group pick history?`)) return
  await runAction(() => api.delete(`/picker/history/${roundId}`), 'Could not remove history entry')
  toast.info('History entry removed')
}

function rollSoloFeature() {
  const pool = soloPool.value
  if (pool.length === 0 || soloPlaying.value) return
  const idx = Math.floor(Math.random() * pool.length)
  soloWinner.value = pool[idx]
  soloPlaying.value = true
  soloPhase.value = 'playing'
  soloPlayTrigger.value += 1
}

function onSoloRevealed() {
  soloPlaying.value = false
  soloPhase.value = 'revealed'
}

function quickSoloPick() {
  const pool = soloPool.value
  if (pool.length === 0) return
  const idx = Math.floor(Math.random() * pool.length)
  soloWinner.value = pool[idx]
  soloPlaying.value = false
  soloPhase.value = 'revealed'
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') {
    void fetchState()
    if (!wsConnected.value && (!ws || ws.readyState === WebSocket.CLOSED)) {
      connectWebSocket()
    }
  }
}

watch(
  () => groupsStore.activeGroupId,
  (nextId, prevId) => {
    if (nextId && nextId !== prevId) {
      lastSpunRoundId = null
      pickerState.value = null
      catalog.value = []
      soloWinner.value = null
      loading.value = true
      disconnectWebSocket()
      void fetchState()
      void loadCatalog()
      connectWebSocket()
    }
  }
)

onMounted(() => {
  void fetchState()
  void loadCatalog()
  connectWebSocket()
  document.addEventListener('visibilitychange', handleVisibilityChange)
  // Fallback polling: every 1.5s when WebSocket is disconnected, and every 2s while an
  // open poll is active so a silently dropped proxy/mobile socket never leaves a user stuck.
  fallbackPollTimer = window.setInterval(() => {
    if (document.visibilityState !== 'visible') return
    if (!wsConnected.value || activeRound.value?.status === 'open') {
      void fetchState()
    }
  }, 1500)
})

onUnmounted(() => {
  unmounted = true
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  if (reconnectTimer) window.clearTimeout(reconnectTimer)
  if (pingTimer) window.clearInterval(pingTimer)
  if (finalizeTimer) window.clearTimeout(finalizeTimer)
  if (fallbackPollTimer) window.clearInterval(fallbackPollTimer)
  ws?.close()
})
</script>
