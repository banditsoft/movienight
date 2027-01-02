<template>
  <div class="max-w-2xl space-y-6">
    <div>
      <h1 class="text-3xl font-bold tracking-tight text-white">Settings</h1>
      <p class="text-slate-300 mt-1 text-[15px]">
        {{ auth.isAdmin ? 'Manage your account, active group, and server administration settings.' : showGroupTab ? 'Manage your account preferences and active group settings.' : 'Manage your profile, appearance, password, and notification preferences.' }}
      </p>
    </div>

    <div
      v-if="showGroupTab || auth.isAdmin"
      class="inline-flex rounded-xl bg-navy-900 border border-navy-700/80 p-1 gap-1"
      role="tablist"
      aria-label="Settings sections"
    >
      <button
        type="button"
        role="tab"
        :aria-selected="activeTab === 'account'"
        class="px-4 py-2 rounded-lg text-sm font-semibold transition-colors"
        :class="activeTab === 'account'
          ? 'bg-brand-500 text-white shadow-sm'
          : 'text-slate-300 hover:text-white hover:bg-navy-800'"
        @click="activeTab = 'account'"
      >
        Account
      </button>
      <button
        v-if="showGroupTab"
        type="button"
        role="tab"
        :aria-selected="activeTab === 'group'"
        class="px-4 py-2 rounded-lg text-sm font-semibold transition-colors"
        :class="activeTab === 'group'
          ? 'bg-brand-500 text-white shadow-sm'
          : 'text-slate-300 hover:text-white hover:bg-navy-800'"
        @click="activeTab = 'group'"
      >
        Group
      </button>
      <button
        v-if="auth.isAdmin"
        type="button"
        role="tab"
        :aria-selected="activeTab === 'admin'"
        class="px-4 py-2 rounded-lg text-sm font-semibold transition-colors"
        :class="activeTab === 'admin'
          ? 'bg-brand-500 text-white shadow-sm'
          : 'text-slate-300 hover:text-white hover:bg-navy-800'"
        @click="activeTab = 'admin'"
      >
        Server Admin
      </button>
    </div>

    <template v-if="activeTab === 'account'">
    <!-- Appearance -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-lg font-bold text-white">Appearance</h2>
        <p class="text-xs text-slate-400 mt-0.5">Choose light, dark, or match your device, plus an accent color theme.</p>
      </div>

      <div>
        <div class="text-xs font-medium text-slate-300 mb-2">Theme Mode</div>
        <div class="grid grid-cols-3 gap-2 max-w-sm">
          <button
            v-for="opt in modeOptions"
            :key="opt.id"
            type="button"
            class="inline-flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition-colors"
            :class="themeStore.mode === opt.id
              ? 'bg-brand-500 border-brand-500 text-white shadow-sm'
              : 'bg-navy-900 border-navy-700 text-slate-300 hover:bg-navy-800'"
            @click="themeStore.setMode(opt.id)"
          >
            <component :is="opt.icon" class="h-4 w-4" />
            <span>{{ opt.label }}</span>
          </button>
        </div>
      </div>

      <div>
        <div class="text-xs font-medium text-slate-300 mb-2">Accent Color</div>
        <div class="flex flex-wrap items-center gap-2.5">
          <button
            v-for="opt in ACCENT_OPTIONS"
            :key="opt.id"
            type="button"
            class="h-8 w-8 rounded-full border-2 transition-transform hover:scale-110"
            :class="themeStore.accent === opt.id ? 'border-slate-100 ring-2 ring-brand-500/40 scale-110' : 'border-transparent'"
            :style="{ backgroundColor: opt.swatch }"
            :title="opt.label"
            :aria-label="`${opt.label} accent theme`"
            @click="themeStore.setAccent(opt.id)"
          />
          <button
            type="button"
            class="h-8 w-8 rounded-full border-2 flex items-center justify-center transition-transform hover:scale-110"
            :class="themeStore.accent === 'custom' ? 'border-slate-100 ring-2 ring-brand-500/40 scale-110' : 'border-navy-600 border-dashed'"
            :style="{ backgroundColor: themeStore.customAccent }"
            title="Custom"
            aria-label="Custom accent theme"
            @click="themeStore.setAccent('custom')"
          >
            <Pipette class="h-3.5 w-3.5 text-white drop-shadow" />
          </button>
        </div>

        <div class="mt-3 flex flex-wrap items-center gap-2.5">
          <label
            for="custom-accent-picker"
            class="text-xs text-slate-400"
          >
            Custom
          </label>
          <input
            id="custom-accent-picker"
            type="color"
            :value="themeStore.customAccent"
            aria-label="Pick a custom accent color"
            class="h-9 w-11 cursor-pointer rounded-lg border border-navy-700 bg-navy-900 p-1"
            @input="onCustomAccentPick"
          />
          <input
            id="custom-accent-hex"
            v-model="customHexInput"
            type="text"
            maxlength="7"
            placeholder="#3b82f6"
            aria-label="Custom accent hex color code"
            spellcheck="false"
            class="w-28 rounded-xl bg-navy-900 border px-3 py-1.5 font-mono text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
            :class="customHexInvalid ? 'border-rose-500' : 'border-navy-700'"
            @input="onCustomHexInput"
            @blur="onCustomHexBlur"
          />
          <span v-if="customHexInvalid" class="text-[11px] text-rose-400">
            Use a hex code like #3b82f6
          </span>
        </div>
      </div>

      <div>
        <label for="movies-per-page" class="block text-xs font-medium text-slate-300 mb-2">
          Movies per page
        </label>
        <select
          id="movies-per-page"
          :value="moviesStore.pageSize"
          class="w-full max-w-xs rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          @change="onPageSizeChange"
        >
          <option v-for="size in PAGE_SIZE_OPTIONS" :key="size" :value="size">
            {{ size }} movies per page
          </option>
        </select>
        <p class="text-[11px] text-slate-400 mt-1.5">
          Applies immediately to your shared movie list on this device.
        </p>
      </div>
    </section>

    <!-- Profile -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <h2 class="text-lg font-bold text-white">Profile</h2>

      <div class="flex items-center gap-4">
        <UserAvatar :name="profile.display_name || '?'" :color="profile.avatar_color" size="lg" />
        <div class="flex flex-wrap gap-2">
          <button
            v-for="color in AVATAR_COLORS"
            :key="color"
            type="button"
            class="h-7 w-7 rounded-full border-2 transition-transform hover:scale-110"
            :class="profile.avatar_color === color ? 'border-white scale-110' : 'border-transparent'"
            :style="{ backgroundColor: color }"
            @click="profile.avatar_color = color"
          />
        </div>
      </div>

      <form class="space-y-4" @submit.prevent="saveProfile">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Display Name</label>
          <input
            v-model="profile.display_name"
            required
            type="text"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
          <input
            v-model="profile.email"
            required
            autocomplete="email"
            type="email"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div v-if="emailChanged">
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Current Password <span class="text-slate-400 font-normal">(required to change email)</span>
          </label>
          <input
            v-model="profile.current_password"
            required
            autocomplete="current-password"
            type="password"
            placeholder="Enter your current password"
            class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <button
          type="submit"
          :disabled="savingProfile"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingProfile ? 'Saving...' : 'Save Profile' }}
        </button>
      </form>
    </section>

    <!-- Notification Preferences -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-lg font-bold text-white">Notification Preferences</h2>
        <p class="text-xs text-slate-400 mt-0.5">Choose which events create in-app and push notifications.</p>
      </div>

      <div class="space-y-3">
        <label
          v-for="item in preferenceItems"
          :key="item.key"
          class="flex items-center justify-between gap-4 rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3 cursor-pointer"
        >
          <div>
            <div class="text-sm font-medium text-white">{{ item.title }}</div>
            <div class="text-xs text-slate-400">{{ item.desc }}</div>
          </div>
          <button
            type="button"
            role="switch"
            :aria-checked="prefs[item.key]"
            class="relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors"
            :class="prefs[item.key] ? 'bg-emerald-500' : 'bg-navy-700'"
            @click="prefs[item.key] = !prefs[item.key]"
          >
            <span
              class="inline-block h-4 w-4 rounded-full bg-white shadow transition-transform"
              :class="prefs[item.key] ? 'translate-x-6' : 'translate-x-1'"
            />
          </button>
        </label>
      </div>

      <button
        type="button"
        :disabled="savingPrefs"
        class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        @click="savePreferences"
      >
        {{ savingPrefs ? 'Saving...' : 'Save Preferences' }}
      </button>

      <!-- Mobile / PWA Push Notifications -->
      <div class="pt-4 border-t border-navy-700/70 space-y-3">
        <div>
          <h3 class="text-sm font-semibold text-white">Push Notifications (This Device)</h3>
          <p class="text-xs text-slate-400 mt-0.5">
            Receive alerts on mobile or desktop even when Movie Night is closed.
          </p>
        </div>

        <div
          v-if="isAndroidApp"
          class="rounded-xl bg-navy-900 border border-navy-700/70 px-4 py-3 space-y-2.5"
        >
          <p class="text-xs text-slate-300">
            Running in the Movie Night Android app. Manage server connection and background
            notification polling in Android App Settings
            <span class="text-slate-400">
              (Background alerts: {{ androidNotifEnabled ? 'Enabled' : 'Disabled' }})
            </span>.
          </p>
          <button
            type="button"
            class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold"
            @click="openAndroidAppSettings"
          >
            Open Android App Settings
          </button>
        </div>
        <p
          v-else-if="!pushServerConfigured"
          class="text-xs text-slate-400 rounded-xl bg-navy-900 border border-navy-700/70 px-3.5 py-2.5"
        >
          Push notifications aren't configured on this server yet. In-app notifications still work.
        </p>
        <p
          v-else-if="!pushBrowserSupported"
          class="text-xs text-slate-400 rounded-xl bg-navy-900 border border-navy-700/70 px-3.5 py-2.5"
        >
          This browser doesn't support Web Push. On iOS, install Movie Night to your Home Screen first.
        </p>
        <div v-else class="flex flex-wrap items-center gap-2.5">
          <button
            v-if="!pushSubscribed"
            type="button"
            :disabled="pushBusy"
            class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold disabled:opacity-50"
            @click="enablePush"
          >
            {{ pushBusy ? 'Enabling...' : 'Enable Push Notifications' }}
          </button>
          <template v-else>
            <button
              type="button"
              :disabled="pushBusy"
              class="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-slate-100 text-xs font-semibold disabled:opacity-50"
              @click="sendTestPush"
            >
              Send Test Notification
            </button>
            <button
              type="button"
              :disabled="pushBusy"
              class="px-4 py-2 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 text-slate-300 hover:text-white text-xs font-semibold disabled:opacity-50"
              @click="disablePush"
            >
              Disable on This Device
            </button>
          </template>
          <span v-if="pushSubscribed" class="text-xs text-emerald-400">
            Enabled on this device
          </span>
        </div>
      </div>
    </section>

    <!-- Change Password -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
      <h2 class="text-lg font-bold text-white">Change Password</h2>
      <form class="space-y-3" @submit.prevent="changePassword">
        <input
          v-model="passwords.current_password"
          required
          type="password"
          placeholder="Current password"
          class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <input
          v-model="passwords.new_password"
          required
          minlength="8"
          type="password"
          placeholder="New password (min 8 characters)"
          class="w-full rounded-xl bg-navy-900 border border-navy-700 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          type="submit"
          :disabled="savingPassword"
          class="px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingPassword ? 'Updating...' : 'Update Password' }}
        </button>
      </form>
    </section>
    </template>

    <template v-if="showGroupTab && activeTab === 'group' && groupsStore.activeGroup">
    <!-- Group: Details & Branding -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
      <div>
        <h2 class="text-lg font-bold text-white">Group Details</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Customize the name, movie list heading, and optional logo for
          <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>.
        </p>
      </div>

      <form class="space-y-4" @submit.prevent="saveGroupDetails">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Name *</label>
            <input
              v-model="groupForm.name"
              required
              type="text"
              maxlength="100"
              placeholder="Friends"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie List Heading</label>
            <input
              v-model="groupForm.movie_list_heading"
              type="text"
              maxlength="100"
              placeholder="Shared Movie List"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Group Logo URL (optional)</label>
          <input
            v-model="groupForm.logo_url"
            type="text"
            maxlength="255"
            placeholder="https://example.com/logo.png"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <p class="text-[11px] text-slate-500 mt-1">Leave blank to use the default server logo/icon.</p>
        </div>

        <button
          type="submit"
          :disabled="savingGroupDetails || !groupForm.name.trim()"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingGroupDetails ? 'Saving...' : 'Save Group Details' }}
        </button>
      </form>
    </section>

    <!-- Group: Feature Film Settings -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5">
      <div>
        <h2 class="text-lg font-bold text-white">Feature Film</h2>
        <p class="text-xs text-slate-400">
          Configure how many movies each member can nominate per group poll and manage pick history for
          <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>.
        </p>
      </div>

      <form class="flex flex-col sm:flex-row sm:items-end gap-3" @submit.prevent="savePickerSettings">
        <div class="max-w-xs flex-1">
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Max nominations per user (1–5)
          </label>
          <select
            v-model.number="pickerMaxNominations"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option v-for="n in 5" :key="n" :value="n">
              {{ n }} movie{{ n === 1 ? '' : 's' }} per user
            </option>
          </select>
        </div>
        <button
          type="submit"
          :disabled="savingPickerSettings"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingPickerSettings ? 'Saving...' : 'Save Setting' }}
        </button>
      </form>

      <div class="pt-4 border-t border-navy-700/70 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div class="text-sm font-medium text-slate-200">Clear Group Pick History</div>
          <div class="text-xs text-slate-400">
            Removes all past group picker results for {{ groupsStore.activeGroup.name }}.
          </div>
        </div>
        <button
          type="button"
          :disabled="clearingPickerHistory"
          class="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl border border-rose-500/40 bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 text-sm font-semibold disabled:opacity-50"
          @click="clearPickerHistory"
        >
          <Trash2 class="h-4 w-4" />
          {{ clearingPickerHistory ? 'Clearing...' : 'Clear All History' }}
        </button>
      </div>
    </section>

    <!-- Group: Movie List Export & Import -->
    <section class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4">
      <div>
        <h2 class="text-lg font-bold text-white">Movie List Export &amp; Import</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Export or import movies for <strong class="text-slate-200">{{ groupsStore.activeGroup.name }}</strong>
          without affecting members, ratings, reviews, or other groups. Duplicate titles are skipped automatically.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <button
          type="button"
          :disabled="moviesTransferBusy"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          @click="exportMoviesList"
        >
          <Download class="h-4 w-4" />
          <span>{{ exportingMovies ? 'Exporting...' : 'Export Movies (.json)' }}</span>
        </button>

        <label
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold cursor-pointer"
          :class="{ 'opacity-50 pointer-events-none': moviesTransferBusy }"
        >
          <Upload class="h-4 w-4" />
          <span>{{ importingMovies ? 'Importing...' : 'Select Movies File' }}</span>
          <input
            ref="moviesFileInput"
            type="file"
            accept=".json,application/json"
            class="sr-only"
            :disabled="moviesTransferBusy"
            @change="onMoviesFileSelected"
          />
        </label>
      </div>

      <div
        v-if="selectedMoviesFile"
        class="rounded-xl bg-brand-500/10 border border-brand-500/30 p-4 space-y-3"
      >
        <div class="text-sm text-slate-100">
          Ready to import <span class="font-semibold">{{ selectedMoviesFile.name }}</span> into
          <span class="font-semibold">{{ groupsStore.activeGroup.name }}</span>. Duplicate titles will be skipped.
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            :disabled="moviesTransferBusy"
            class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-semibold disabled:opacity-50"
            @click="confirmImportMovies"
          >
            {{ importingMovies ? 'Importing...' : 'Import Movies' }}
          </button>
          <button
            type="button"
            :disabled="moviesTransferBusy"
            class="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-slate-200 text-xs font-semibold disabled:opacity-50"
            @click="clearSelectedMoviesFile"
          >
            Cancel
          </button>
        </div>
      </div>

      <div
        v-if="lastMoviesImportResult"
        class="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-xs text-emerald-100 space-y-1.5"
      >
        <p class="font-medium">
          Imported {{ lastMoviesImportResult.imported_count }} movie{{ lastMoviesImportResult.imported_count === 1 ? '' : 's' }}.
          Skipped {{ lastMoviesImportResult.skipped_count }} duplicate{{ lastMoviesImportResult.skipped_count === 1 ? '' : 's' }}.
        </p>
        <p
          v-if="lastMoviesImportResult.skipped_titles.length > 0"
          class="text-emerald-200/80"
        >
          Skipped: {{ lastMoviesImportResult.skipped_titles.join(', ') }}
        </p>
      </div>
    </section>
    </template>

    <template v-if="auth.isAdmin && activeTab === 'admin'">
    <ServerGroupsAdminCard
      ref="groupsCardRef"
      :server-users="serverUsers"
      @changed="refreshServerAdminData"
    />

    <ServerUsersAdminCard
      :users="serverUsers"
      :loading="loadingServerUsers"
      @changed="refreshServerAdminData"
    />

    <!-- Admin: Backup & Restore -->
    <section
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Backup &amp; Restore</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Admin only. Export the entire database as a JSON backup or restore from a previous backup file.
        </p>
      </div>

      <div class="rounded-xl bg-amber-500/10 border border-amber-500/30 px-4 py-3 text-xs text-amber-200 flex gap-2.5 items-start">
        <AlertTriangle class="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
        <p>
          <span class="font-semibold text-amber-100">Store backups securely.</span>
          Exported files contain sensitive server data including password hashes, invites, push subscriptions,
          and server secrets (<code class="font-mono">SECRET_KEY</code> and VAPID keys).
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <button
          type="button"
          :disabled="backupBusy"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          @click="exportBackup"
        >
          <Download class="h-4 w-4" />
          <span>{{ exportingBackup ? 'Exporting...' : 'Export Backup (.json)' }}</span>
        </button>

        <label
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold cursor-pointer"
          :class="{ 'opacity-50 pointer-events-none': backupBusy }"
        >
          <Upload class="h-4 w-4" />
          <span>{{ restoringBackup ? 'Restoring...' : 'Select Backup File' }}</span>
          <input
            ref="backupFileInput"
            type="file"
            accept=".json,application/json"
            class="sr-only"
            :disabled="backupBusy"
            @change="onBackupFileSelected"
          />
        </label>
      </div>

      <div
        v-if="selectedBackupFile"
        class="rounded-xl bg-red-500/10 border border-red-500/30 p-4 space-y-3"
      >
        <div class="text-sm text-red-100">
          Ready to restore <span class="font-semibold">{{ selectedBackupFile.name }}</span>.
          This will <span class="font-semibold">replace all existing data</span> in the database.
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            :disabled="backupBusy"
            class="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-semibold disabled:opacity-50"
            @click="confirmRestoreBackup"
          >
            {{ restoringBackup ? 'Restoring...' : 'Overwrite & Restore' }}
          </button>
          <button
            type="button"
            :disabled="backupBusy"
            class="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-slate-200 text-xs font-semibold disabled:opacity-50"
            @click="clearSelectedBackupFile"
          >
            Cancel
          </button>
        </div>
      </div>
    </section>

    <!-- Admin: Branding -->
    <section
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Branding</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Customize the headings and optional sidebar logo shown to all members. Changes apply immediately.
        </p>
      </div>

      <form class="space-y-4" @submit.prevent="saveBrandingSettings">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Sidebar Heading</label>
            <input
              v-model="adminForm.sidebar_heading"
              type="text"
              maxlength="100"
              placeholder="Movie Night"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Movie List Heading</label>
            <input
              v-model="adminForm.movie_list_heading"
              type="text"
              maxlength="100"
              placeholder="Shared Movie List"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Sidebar Logo URL (optional)</label>
          <input
            v-model="adminForm.sidebar_logo_url"
            type="text"
            maxlength="255"
            placeholder="https://example.com/logo.png"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <p class="text-[11px] text-slate-500 mt-1">Leave blank to use the default text/icon header.</p>
        </div>

        <button
          type="submit"
          :disabled="savingBranding"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingBranding ? 'Saving...' : 'Save Branding' }}
        </button>
      </form>
    </section>

    <!-- Admin: Email / SMTP -->
    <section
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Email / SMTP</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Optional. Requires an accessible SMTP mail relay (local host/LAN MTA or external provider).
          Leave Host blank to disable email; the app works fully with copyable invite and password reset links.
        </p>
      </div>

      <form class="space-y-4" @submit.prevent="saveSmtpSettings">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div class="sm:col-span-2">
            <label class="block text-xs font-medium text-slate-300 mb-1.5">SMTP Host</label>
            <input
              v-model="adminForm.smtp_host"
              type="text"
              maxlength="255"
              placeholder="host.docker.internal or smtp.example.com"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Port</label>
            <input
              v-model.number="adminForm.smtp_port"
              type="number"
              min="1"
              max="65535"
              placeholder="587"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">From Email</label>
            <input
              v-model="adminForm.smtp_from_email"
              type="text"
              maxlength="255"
              placeholder="movienight@example.com"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">From Name (optional)</label>
            <input
              v-model="adminForm.smtp_from_name"
              type="text"
              maxlength="100"
              placeholder="Defaults to sidebar heading"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">Username (optional)</label>
            <input
              v-model="adminForm.smtp_username"
              type="text"
              maxlength="255"
              autocomplete="off"
              placeholder="Leave blank for unauthenticated relay"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-300 mb-1.5">
              Password
              <span v-if="adminMeta.smtp_password_set" class="text-emerald-400 font-normal"> · saved</span>
            </label>
            <div class="flex gap-2">
              <input
                v-model="adminSecrets.smtp_password"
                type="password"
                maxlength="512"
                autocomplete="new-password"
                :placeholder="adminMeta.smtp_password_set ? '•••••••• (leave blank to keep)' : 'Optional'"
                class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              <button
                v-if="adminMeta.smtp_password_set"
                type="button"
                class="px-3 py-2 rounded-xl border border-navy-600 text-xs text-slate-300 hover:bg-navy-800 shrink-0"
                @click="clearSmtpPassword"
              >
                Clear
              </button>
            </div>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-6">
          <label class="inline-flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input v-model="adminForm.smtp_use_tls" type="checkbox" class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500" />
            Use STARTTLS (port 587)
          </label>
          <label class="inline-flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input v-model="adminForm.smtp_use_ssl" type="checkbox" class="rounded border-navy-600 bg-navy-900 text-brand-500 focus:ring-brand-500" />
            Use implicit SSL/TLS (port 465)
          </label>
        </div>

        <div class="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            :disabled="savingSmtp"
            class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
          >
            {{ savingSmtp ? 'Saving...' : 'Save SMTP Settings' }}
          </button>
          <button
            type="button"
            :disabled="sendingTestEmail || !adminMeta.smtp_configured"
            :title="adminMeta.smtp_configured ? 'Send a test email to your account address' : 'Save SMTP Host and From Email first'"
            class="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-600 text-white text-sm font-semibold disabled:opacity-50 disabled:cursor-not-allowed"
            @click="sendTestEmail"
          >
            <Mail class="h-4 w-4" />
            {{ sendingTestEmail ? 'Sending...' : 'Send Test Email' }}
          </button>
          <span class="text-xs text-slate-400">
            Status: {{ adminMeta.smtp_configured ? 'Configured' : 'Disabled — save host & from email to enable test' }}
          </span>
        </div>
      </form>
    </section>

    <!-- Admin: Integrations (TMDB & Web Push Contact) -->
    <section
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-4"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Integrations</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Optional TMDB movie metadata lookup and Web Push contact email.
          Stored secrets are masked and excluded from JSON backup downloads.
        </p>
      </div>

      <form class="space-y-4" @submit.prevent="saveIntegrationSettings">
        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            TMDB API v3 Key
            <span v-if="adminMeta.tmdb_api_key_set" class="text-emerald-400 font-normal"> · saved</span>
          </label>
          <div class="flex gap-2">
            <input
              v-model="adminSecrets.tmdb_api_key"
              type="password"
              maxlength="255"
              autocomplete="new-password"
              :placeholder="adminMeta.tmdb_api_key_set ? '•••••••• (leave blank to keep)' : 'Enter TMDB v3 API key'"
              class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
            <button
              v-if="adminMeta.tmdb_api_key_set"
              type="button"
              class="px-3 py-2 rounded-xl border border-navy-600 text-xs text-slate-300 hover:bg-navy-800 shrink-0"
              @click="clearTmdbKey"
            >
              Clear
            </button>
          </div>
          <p class="text-[11px] text-slate-500 mt-1">
            Enables movie search and poster/metadata import. Leave blank to add movies manually.
          </p>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-300 mb-1.5">Web Push Contact Email (VAPID Subject)</label>
          <input
            v-model="adminForm.vapid_subject"
            type="text"
            maxlength="255"
            placeholder="mailto:you@yourdomain.com"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <p class="text-[11px] text-slate-500 mt-1">
            Optional contact URI sent with Web Push notifications. Defaults to your app base URL when blank.
          </p>
        </div>

        <button
          type="submit"
          :disabled="savingIntegrations"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingIntegrations ? 'Saving...' : 'Save Integrations' }}
        </button>
      </form>
    </section>

    <!-- Admin: Sessions -->
    <section
      class="rounded-2xl bg-navy-850 border border-navy-700/80 p-6 space-y-5"
    >
      <div>
        <h2 class="text-lg font-bold text-white">Sessions</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          Control how long new logins stay signed in or force all devices to sign in again.
        </p>
      </div>

      <form class="flex flex-col sm:flex-row sm:items-end gap-3" @submit.prevent="saveSessionSettings">
        <div class="max-w-xs flex-1">
          <label class="block text-xs font-medium text-slate-300 mb-1.5">
            Session duration
          </label>
          <select
            v-model.number="adminForm.session_expire_days"
            class="w-full bg-navy-900 border border-navy-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option v-for="d in sessionDurationOptions" :key="d" :value="d">
              {{ d }} day{{ d === 1 ? '' : 's' }}
            </option>
          </select>
        </div>
        <button
          type="submit"
          :disabled="savingSessions"
          class="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-sm font-semibold disabled:opacity-50"
        >
          {{ savingSessions ? 'Saving...' : 'Save Session Limit' }}
        </button>
      </form>
      <p class="text-[11px] text-slate-500 -mt-3">
        Applies to new logins only — existing sessions keep their current expiry.
      </p>

      <div class="pt-4 border-t border-navy-700/70 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div class="text-sm font-medium text-slate-200">Log Out All Sessions</div>
          <div class="text-xs text-slate-400">
            Immediately signs out every member on all devices, including this one.
          </div>
        </div>
        <button
          type="button"
          :disabled="loggingOutAll"
          class="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl border border-rose-500/40 bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 text-sm font-semibold disabled:opacity-50 shrink-0"
          @click="logoutAllSessions"
        >
          {{ loggingOutAll ? 'Signing out...' : 'Log Out All Sessions' }}
        </button>
      </div>
    </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { AlertTriangle, Download, Mail, Monitor, Moon, Pipette, Sun, Trash2, Upload } from 'lucide-vue-next'
import ServerGroupsAdminCard from '@/components/ServerGroupsAdminCard.vue'
import ServerUsersAdminCard from '@/components/ServerUsersAdminCard.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import { useGroupsStore } from '@/stores/groups'
import { useMembersStore } from '@/stores/members'
import { PAGE_SIZE_OPTIONS, useMoviesStore } from '@/stores/movies'
import { ACCENT_OPTIONS, normalizeHexColor, useThemeStore, type ThemeMode } from '@/stores/theme'
import { useToastStore } from '@/stores/toast'
import type { AdminSettingsResponse, PickerSettingsResponse, PushStatusResponse, ServerUser, User, UserSettings } from '@/types'
import { AVATAR_COLORS } from '@/utils/avatar'
import {
  getExistingPushSubscription,
  isPushSupported,
  subscribeToWebPush,
  unsubscribeFromWebPush,
} from '@/utils/push'

const auth = useAuthStore()
const configStore = useConfigStore()
const groupsStore = useGroupsStore()
const router = useRouter()
const membersStore = useMembersStore()
const moviesStore = useMoviesStore()
const themeStore = useThemeStore()
const toast = useToastStore()

const customHexInput = ref(themeStore.customAccent)
const customHexInvalid = ref(false)

function onCustomAccentPick(event: Event) {
  const target = event.target as HTMLInputElement
  customHexInput.value = target.value
  customHexInvalid.value = false
  themeStore.setCustomAccent(target.value)
}

function onCustomHexInput() {
  const raw = customHexInput.value.trim()
  if (!raw) {
    customHexInvalid.value = false
    return
  }
  const normalized = normalizeHexColor(raw)
  if (normalized) {
    customHexInvalid.value = false
    themeStore.setCustomAccent(normalized)
  } else {
    customHexInvalid.value = true
  }
}

function onCustomHexBlur() {
  const normalized = normalizeHexColor(customHexInput.value)
  if (normalized) {
    customHexInput.value = normalized
    customHexInvalid.value = false
    themeStore.setCustomAccent(normalized)
  } else {
    customHexInput.value = themeStore.customAccent
    customHexInvalid.value = false
  }
}

const activeTab = ref<'account' | 'group' | 'admin'>('account')
const showGroupTab = computed(() => Boolean(groupsStore.activeGroup && groupsStore.isGroupAdmin))

const groupForm = reactive({
  name: '',
  movie_list_heading: '',
  logo_url: '',
})
const savingGroupDetails = ref(false)

const serverUsers = ref<ServerUser[]>([])
const loadingServerUsers = ref(false)
const groupsCardRef = ref<InstanceType<typeof ServerGroupsAdminCard> | null>(null)

function syncGroupForm() {
  const grp = groupsStore.activeGroup
  if (grp) {
    groupForm.name = grp.name
    groupForm.movie_list_heading = grp.movie_list_heading
    groupForm.logo_url = grp.logo_url
    pickerMaxNominations.value = grp.picker_max_nominations
  }
}

async function loadServerUsers() {
  if (!auth.isAdmin) return
  loadingServerUsers.value = true
  try {
    const { data } = await api.get<ServerUser[]>('/admin/users')
    serverUsers.value = data
  } catch {
    // Non-fatal
  } finally {
    loadingServerUsers.value = false
  }
}

async function refreshServerAdminData() {
  await loadServerUsers()
  await groupsCardRef.value?.loadAllGroups()
  syncGroupForm()
  if (activeTab.value === 'group' && !showGroupTab.value) {
    activeTab.value = auth.isAdmin ? 'admin' : 'account'
  }
}

async function saveGroupDetails() {
  const grp = groupsStore.activeGroup
  if (!grp || !groupForm.name.trim()) return
  savingGroupDetails.value = true
  try {
    await groupsStore.updateGroup(grp.id, {
      name: groupForm.name.trim(),
      movie_list_heading: groupForm.movie_list_heading.trim() || 'Shared Movie List',
      logo_url: groupForm.logo_url.trim(),
    })
    syncGroupForm()
    groupsCardRef.value?.loadAllGroups()
    toast.success('Group details saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save group details'))
  } finally {
    savingGroupDetails.value = false
  }
}

const modeOptions: { id: ThemeMode; label: string; icon: typeof Moon }[] = [
  { id: 'dark', label: 'Dark', icon: Moon },
  { id: 'light', label: 'Light', icon: Sun },
  { id: 'system', label: 'System', icon: Monitor },
]

async function onPageSizeChange(event: Event) {
  const target = event.target as HTMLSelectElement
  const next = Number(target.value)
  if (!Number.isFinite(next)) return
  try {
    await moviesStore.setPageSize(next)
    toast.success(`Showing ${next} movies per page`)
  } catch {
    toast.error('Could not update movies per page')
  }
}

const profile = reactive({
  display_name: auth.user?.display_name || '',
  email: auth.user?.email || '',
  current_password: '',
  avatar_color: auth.user?.avatar_color || '#3b82f6',
})

const emailChanged = computed(() => {
  const next = profile.email.trim().toLowerCase()
  const current = (auth.user?.email || '').trim().toLowerCase()
  return Boolean(next) && next !== current
})

const prefs = reactive<UserSettings>({
  notification_new_movies: true,
  notification_new_ratings: false,
  notification_new_reviews: false,
})

const passwords = reactive({
  current_password: '',
  new_password: '',
})

const savingProfile = ref(false)
const savingPrefs = ref(false)
const savingPassword = ref(false)

const exportingBackup = ref(false)
const restoringBackup = ref(false)
const backupBusy = computed(() => exportingBackup.value || restoringBackup.value)
const selectedBackupFile = ref<File | null>(null)
const backupFileInput = ref<HTMLInputElement | null>(null)

interface MoviesImportResult {
  message: string
  imported_count: number
  skipped_count: number
  total_in_file: number
  skipped_titles: string[]
}

const exportingMovies = ref(false)
const importingMovies = ref(false)
const moviesTransferBusy = computed(() => exportingMovies.value || importingMovies.value)
const selectedMoviesFile = ref<File | null>(null)
const moviesFileInput = ref<HTMLInputElement | null>(null)
const lastMoviesImportResult = ref<MoviesImportResult | null>(null)

const isAndroidApp = typeof window !== 'undefined' && Boolean(window.MovieNightAndroid)
const androidNotifEnabled = ref(
  isAndroidApp ? Boolean(window.MovieNightAndroid?.isNotificationsEnabled()) : false
)

function refreshAndroidStatus() {
  if (isAndroidApp) {
    androidNotifEnabled.value = Boolean(window.MovieNightAndroid?.isNotificationsEnabled())
  }
}

function openAndroidAppSettings() {
  window.MovieNightAndroid?.openAppSettings()
}

if (typeof document !== 'undefined' && isAndroidApp) {
  document.addEventListener('visibilitychange', refreshAndroidStatus)
  window.addEventListener('focus', refreshAndroidStatus)
  onUnmounted(() => {
    document.removeEventListener('visibilitychange', refreshAndroidStatus)
    window.removeEventListener('focus', refreshAndroidStatus)
  })
}

const pushServerConfigured = ref(false)
const pushBrowserSupported = isPushSupported()
const pushSubscribed = ref(false)
const pushBusy = ref(false)

const pickerMaxNominations = ref(1)
const savingPickerSettings = ref(false)
const clearingPickerHistory = ref(false)

const adminForm = reactive({
  sidebar_heading: 'Movie Night',
  movie_list_heading: 'Shared Movie List',
  sidebar_logo_url: '',
  smtp_host: '',
  smtp_port: 587,
  smtp_username: '',
  smtp_from_email: '',
  smtp_from_name: '',
  smtp_use_tls: true,
  smtp_use_ssl: false,
  vapid_subject: '',
  session_expire_days: 30,
})
const sessionDurationOptions = [1, 7, 14, 30, 90]
const adminSecrets = reactive({
  smtp_password: '',
  tmdb_api_key: '',
})
const adminMeta = reactive({
  smtp_password_set: false,
  smtp_configured: false,
  tmdb_api_key_set: false,
  tmdb_configured: false,
})
const savingBranding = ref(false)
const savingSmtp = ref(false)
const savingIntegrations = ref(false)
const savingSessions = ref(false)
const loggingOutAll = ref(false)
const sendingTestEmail = ref(false)

function applyAdminSettings(data: AdminSettingsResponse) {
  adminForm.sidebar_heading = data.sidebar_heading
  adminForm.movie_list_heading = data.movie_list_heading
  adminForm.sidebar_logo_url = data.sidebar_logo_url
  adminForm.smtp_host = data.smtp_host
  adminForm.smtp_port = data.smtp_port
  adminForm.smtp_username = data.smtp_username
  adminForm.smtp_from_email = data.smtp_from_email
  adminForm.smtp_from_name = data.smtp_from_name
  adminForm.smtp_use_tls = data.smtp_use_tls
  adminForm.smtp_use_ssl = data.smtp_use_ssl
  adminForm.vapid_subject = data.vapid_subject
  adminForm.session_expire_days = data.session_expire_days
  adminMeta.smtp_password_set = data.smtp_password_set
  adminMeta.smtp_configured = data.smtp_configured
  adminMeta.tmdb_api_key_set = data.tmdb_api_key_set
  adminMeta.tmdb_configured = data.tmdb_configured
  configStore.applyConfig({
    sidebar_heading: data.sidebar_heading,
    movie_list_heading: data.movie_list_heading,
    sidebar_logo_url: data.sidebar_logo_url,
    email_enabled: data.smtp_configured,
  })
}

const preferenceItems: { key: keyof UserSettings; title: string; desc: string }[] = [
  { key: 'notification_new_movies', title: 'New movies added', desc: 'Alert when a member adds a movie to the list.' },
  { key: 'notification_new_ratings', title: 'New ratings', desc: 'Alert when someone rates a movie you have rated.' },
  { key: 'notification_new_reviews', title: 'New reviews', desc: 'Alert when a new short review is posted.' },
]

async function loadSettings() {
  try {
    const { data } = await api.get<UserSettings>('/profile/settings')
    Object.assign(prefs, data)
  } catch {
    // Keep defaults
  }

  try {
    const { data } = await api.get<PushStatusResponse>('/notifications/push/status')
    pushServerConfigured.value = data.configured
  } catch {
    pushServerConfigured.value = false
  }

  if (pushBrowserSupported) {
    const existing = await getExistingPushSubscription()
    pushSubscribed.value = Boolean(existing)
  }

  syncGroupForm()

  if (showGroupTab.value) {
    try {
      const { data } = await api.get<PickerSettingsResponse>('/picker/settings')
      pickerMaxNominations.value = data.max_nominations
    } catch {
      // Keep default
    }
  }

  if (auth.isAdmin) {
    void loadServerUsers()
    try {
      const { data } = await api.get<AdminSettingsResponse>('/admin/settings')
      applyAdminSettings(data)
    } catch {
      // Keep defaults
    }
  }
}

async function saveBrandingSettings() {
  savingBranding.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      sidebar_heading: adminForm.sidebar_heading,
      movie_list_heading: adminForm.movie_list_heading,
      sidebar_logo_url: adminForm.sidebar_logo_url,
    })
    applyAdminSettings(data)
    toast.success('Branding settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save branding settings'))
  } finally {
    savingBranding.value = false
  }
}

async function saveSmtpSettings() {
  savingSmtp.value = true
  try {
    const payload: Record<string, unknown> = {
      smtp_host: adminForm.smtp_host,
      smtp_port: Number(adminForm.smtp_port) || 587,
      smtp_username: adminForm.smtp_username,
      smtp_from_email: adminForm.smtp_from_email,
      smtp_from_name: adminForm.smtp_from_name,
      smtp_use_tls: adminForm.smtp_use_tls,
      smtp_use_ssl: adminForm.smtp_use_ssl,
    }
    if (adminSecrets.smtp_password) {
      payload.smtp_password = adminSecrets.smtp_password
    }
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', payload)
    adminSecrets.smtp_password = ''
    applyAdminSettings(data)
    toast.success('SMTP settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save SMTP settings'))
  } finally {
    savingSmtp.value = false
  }
}

async function clearSmtpPassword() {
  savingSmtp.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      clear_smtp_password: true,
    })
    adminSecrets.smtp_password = ''
    applyAdminSettings(data)
    toast.success('SMTP password cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear SMTP password'))
  } finally {
    savingSmtp.value = false
  }
}

async function saveIntegrationSettings() {
  savingIntegrations.value = true
  try {
    const payload: Record<string, unknown> = {
      vapid_subject: adminForm.vapid_subject,
    }
    if (adminSecrets.tmdb_api_key.trim()) {
      payload.tmdb_api_key = adminSecrets.tmdb_api_key.trim()
    }
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', payload)
    adminSecrets.tmdb_api_key = ''
    applyAdminSettings(data)
    toast.success('Integration settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save integration settings'))
  } finally {
    savingIntegrations.value = false
  }
}

async function clearTmdbKey() {
  savingIntegrations.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      clear_tmdb_api_key: true,
    })
    adminSecrets.tmdb_api_key = ''
    applyAdminSettings(data)
    toast.success('TMDB API key cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear TMDB API key'))
  } finally {
    savingIntegrations.value = false
  }
}

async function saveSessionSettings() {
  savingSessions.value = true
  try {
    const { data } = await api.put<AdminSettingsResponse>('/admin/settings', {
      session_expire_days: adminForm.session_expire_days,
    })
    applyAdminSettings(data)
    toast.success(`Session duration set to ${data.session_expire_days} day${data.session_expire_days === 1 ? '' : 's'}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save session duration'))
  } finally {
    savingSessions.value = false
  }
}

async function logoutAllSessions() {
  if (!window.confirm('Sign out all members on every device, including yourself?')) return
  loggingOutAll.value = true
  try {
    await api.post('/admin/sessions/logout-all')
    auth.clearSession()
    await router.replace('/login')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to log out all sessions'))
  } finally {
    loggingOutAll.value = false
  }
}

async function sendTestEmail() {
  sendingTestEmail.value = true
  try {
    const { data } = await api.post<{ ok: boolean; sent_to: string }>('/admin/email/test')
    toast.success(`Test email sent to ${data.sent_to}`)
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to send test email'))
  } finally {
    sendingTestEmail.value = false
  }
}

async function savePickerSettings() {
  savingPickerSettings.value = true
  try {
    const { data } = await api.put<PickerSettingsResponse>('/picker/settings', {
      max_nominations: pickerMaxNominations.value,
    })
    pickerMaxNominations.value = data.max_nominations
    toast.success('Picker settings saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save picker settings'))
  } finally {
    savingPickerSettings.value = false
  }
}

async function clearPickerHistory() {
  if (!window.confirm('Clear all group pick history? This cannot be undone.')) return
  clearingPickerHistory.value = true
  try {
    await api.delete('/picker/history')
    toast.success('Group pick history cleared')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to clear picker history'))
  } finally {
    clearingPickerHistory.value = false
  }
}

async function enablePush() {
  pushBusy.value = true
  try {
    await subscribeToWebPush()
    pushSubscribed.value = true
    toast.success('Push notifications enabled on this device')
  } catch (err) {
    const msg = err instanceof Error ? err.message : extractApiError(err, 'Failed to enable push notifications')
    toast.error(msg)
  } finally {
    pushBusy.value = false
  }
}

async function disablePush() {
  pushBusy.value = true
  try {
    await unsubscribeFromWebPush()
    pushSubscribed.value = false
    toast.success('Push notifications disabled on this device')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to disable push notifications'))
  } finally {
    pushBusy.value = false
  }
}

async function sendTestPush() {
  pushBusy.value = true
  try {
    const { data } = await api.post<{ sent: number }>('/notifications/push/test')
    if (data.sent > 0) {
      toast.success('Test notification sent')
    } else {
      toast.error('No active push subscription found on the server')
    }
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to send test notification'))
  } finally {
    pushBusy.value = false
  }
}

async function saveProfile() {
  savingProfile.value = true
  try {
    const payload: {
      display_name: string
      avatar_color: string
      email?: string
      current_password?: string
    } = {
      display_name: profile.display_name.trim(),
      avatar_color: profile.avatar_color,
    }
    if (emailChanged.value) {
      payload.email = profile.email.trim()
      payload.current_password = profile.current_password
    }
    const { data } = await api.put<User>('/profile', payload)
    auth.updateLocalUser(data)
    profile.email = data.email
    profile.current_password = ''
    membersStore.fetchMembers().catch(() => {})
    toast.success('Profile updated')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save profile'))
  } finally {
    savingProfile.value = false
  }
}

async function savePreferences() {
  savingPrefs.value = true
  try {
    const { data } = await api.put<UserSettings>('/profile/settings', prefs)
    Object.assign(prefs, data)
    toast.success('Preferences saved')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to save preferences'))
  } finally {
    savingPrefs.value = false
  }
}

async function changePassword() {
  savingPassword.value = true
  try {
    await api.put('/profile/password', passwords)
    passwords.current_password = ''
    passwords.new_password = ''
    toast.success('Password updated')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to change password'))
  } finally {
    savingPassword.value = false
  }
}

function onBackupFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  selectedBackupFile.value = file
}

function clearSelectedBackupFile() {
  selectedBackupFile.value = null
  if (backupFileInput.value) {
    backupFileInput.value.value = ''
  }
}

async function exportBackup() {
  exportingBackup.value = true
  try {
    const response = await api.get<Blob>('/admin/backup/export', { responseType: 'blob' })
    const disposition = response.headers['content-disposition'] as string | undefined
    const match = disposition?.match(/filename="?([^"]+)"?/)
    const filename = match?.[1] || `movienight-backup-${new Date().toISOString().slice(0, 10)}.json`

    const url = window.URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    toast.success('Backup exported')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to export backup'))
  } finally {
    exportingBackup.value = false
  }
}

async function confirmRestoreBackup() {
  if (!selectedBackupFile.value) return
  restoringBackup.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedBackupFile.value)
    const { data } = await api.post<{ message: string; total_rows: number }>(
      '/admin/backup/import',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } },
    )
    clearSelectedBackupFile()
    toast.success(`Backup restored (${data.total_rows} records).`)

    // Verify whether the current session is still valid after SECRET_KEY / user restore.
    try {
      const me = await api.get<User>('/auth/me')
      auth.updateLocalUser(me.data)
      await groupsStore.fetchGroups()
      if (groupsStore.hasGroups) {
        membersStore.fetchMembers().catch(() => {})
      }
      await loadSettings()
      await refreshServerAdminData()
    } catch {
      auth.clearSession()
      router.replace('/login')
    }
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to restore backup'))
  } finally {
    restoringBackup.value = false
  }
}

function onMoviesFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  selectedMoviesFile.value = file
  if (file) {
    lastMoviesImportResult.value = null
  }
}

function clearSelectedMoviesFile() {
  selectedMoviesFile.value = null
  if (moviesFileInput.value) {
    moviesFileInput.value.value = ''
  }
}

async function exportMoviesList() {
  exportingMovies.value = true
  try {
    const response = await api.get<Blob>('/admin/backup/movies/export', { responseType: 'blob' })
    const disposition = response.headers['content-disposition'] as string | undefined
    const match = disposition?.match(/filename="?([^"]+)"?/)
    const filename = match?.[1] || `movienight-movies-${new Date().toISOString().slice(0, 10)}.json`

    const url = window.URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    toast.success('Movie list exported')
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to export movie list'))
  } finally {
    exportingMovies.value = false
  }
}

async function confirmImportMovies() {
  if (!selectedMoviesFile.value) return
  importingMovies.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedMoviesFile.value)
    const { data } = await api.post<MoviesImportResult>(
      '/admin/backup/movies/import',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } },
    )
    clearSelectedMoviesFile()
    lastMoviesImportResult.value = data
    toast.success(data.message)
    moviesStore.fetchMovies().catch(() => {})
  } catch (err) {
    toast.error(extractApiError(err, 'Failed to import movie list'))
  } finally {
    importingMovies.value = false
  }
}

watch(
  () => groupsStore.activeGroupId,
  () => {
    syncGroupForm()
    if (showGroupTab.value) {
      api
        .get<PickerSettingsResponse>('/picker/settings')
        .then(({ data }) => {
          pickerMaxNominations.value = data.max_nominations
        })
        .catch(() => {})
    } else if (activeTab.value === 'group') {
      activeTab.value = auth.isAdmin ? 'admin' : 'account'
    }
  }
)

onMounted(loadSettings)
</script>
