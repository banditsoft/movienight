package com.banditsoft.movienight

import android.content.Context
import android.net.Uri

class AppPrefs(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    var serverUrl: String?
        get() = prefs.getString(KEY_SERVER_URL, null)?.takeIf { it.isNotBlank() }
        set(value) {
            val normalized = value?.let { normalizeServerUrl(it) }
            val previous = serverUrl
            prefs.edit().apply {
                if (normalized == null) remove(KEY_SERVER_URL) else putString(KEY_SERVER_URL, normalized)
                if (previous != normalized) {
                    remove(KEY_AUTH_TOKEN)
                    putLong(KEY_LAST_NOTIFIED_ID, UNINITIALIZED_ID)
                }
            }.apply()
        }

    var authToken: String?
        get() = prefs.getString(KEY_AUTH_TOKEN, null)?.takeIf { it.isNotBlank() }
        set(value) {
            val clean = value?.trim()?.takeIf { it.isNotBlank() }
            val previous = authToken
            prefs.edit().apply {
                if (clean == null) {
                    remove(KEY_AUTH_TOKEN)
                    putLong(KEY_LAST_NOTIFIED_ID, UNINITIALIZED_ID)
                } else {
                    putString(KEY_AUTH_TOKEN, clean)
                    if (previous != null && previous != clean) {
                        putLong(KEY_LAST_NOTIFIED_ID, UNINITIALIZED_ID)
                    }
                }
            }.apply()
        }

    var notificationsEnabled: Boolean
        get() = prefs.getBoolean(KEY_NOTIFICATIONS_ENABLED, false)
        set(value) {
            prefs.edit().putBoolean(KEY_NOTIFICATIONS_ENABLED, value).apply()
        }

    var lastNotifiedId: Long
        get() = prefs.getLong(KEY_LAST_NOTIFIED_ID, UNINITIALIZED_ID)
        set(value) {
            prefs.edit().putLong(KEY_LAST_NOTIFIED_ID, value).apply()
        }

    fun clearSession() {
        prefs.edit()
            .remove(KEY_AUTH_TOKEN)
            .putLong(KEY_LAST_NOTIFIED_ID, UNINITIALIZED_ID)
            .apply()
    }

    companion object {
        private const val PREFS_NAME = "movienight_prefs"
        private const val KEY_SERVER_URL = "server_url"
        private const val KEY_AUTH_TOKEN = "auth_token"
        private const val KEY_NOTIFICATIONS_ENABLED = "notifications_enabled"
        private const val KEY_LAST_NOTIFIED_ID = "last_notified_id"
        const val UNINITIALIZED_ID = -1L

        fun normalizeServerUrl(raw: String): String? {
            val trimmed = raw.trim()
            if (trimmed.isEmpty()) return null
            val withScheme = if (trimmed.startsWith("http://", ignoreCase = true) ||
                trimmed.startsWith("https://", ignoreCase = true)
            ) {
                trimmed
            } else {
                "https://$trimmed"
            }

            val parsed = Uri.parse(withScheme)
            val scheme = parsed.scheme?.lowercase() ?: return null
            if (scheme != "http" && scheme != "https") return null
            val host = parsed.host?.takeIf { it.isNotBlank() } ?: return null

            val portPart = if (parsed.port != -1) ":${parsed.port}" else ""
            val pathPart = parsed.encodedPath?.trimEnd('/').orEmpty()
            return "$scheme://$host$portPart$pathPart"
        }

        fun isSameOrigin(candidateUrl: String?, serverUrl: String?): Boolean {
            if (candidateUrl.isNullOrBlank() || serverUrl.isNullOrBlank()) return false
            val a = Uri.parse(candidateUrl)
            val b = Uri.parse(serverUrl)
            val aScheme = a.scheme?.lowercase() ?: return false
            val bScheme = b.scheme?.lowercase() ?: return false
            val aHost = a.host?.lowercase() ?: return false
            val bHost = b.host?.lowercase() ?: return false
            return aScheme == bScheme &&
                aHost == bHost &&
                effectivePort(aScheme, a.port) == effectivePort(bScheme, b.port)
        }

        private fun effectivePort(scheme: String, port: Int): Int {
            if (port != -1) return port
            return if (scheme == "https") 443 else 80
        }
    }
}
