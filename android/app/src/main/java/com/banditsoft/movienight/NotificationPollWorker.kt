package com.banditsoft.movienight

import android.annotation.SuppressLint
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class NotificationPollWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : CoroutineWorker(appContext, workerParams) {

    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        when (pollOnce(applicationContext)) {
            is PollOutcome.Success -> Result.success()
            PollOutcome.Unauthorized -> Result.success()
            PollOutcome.Skipped -> Result.success()
            is PollOutcome.Error -> Result.retry()
        }
    }

    sealed class PollOutcome {
        data class Success(
            val postedCount: Int,
            val unreadCount: Int,
            val initializedHighWater: Boolean
        ) : PollOutcome()

        data object Unauthorized : PollOutcome()
        data object Skipped : PollOutcome()
        data class Error(val message: String) : PollOutcome()
    }

    private data class RemoteNotification(
        val id: Long,
        val title: String,
        val body: String,
        val link: String
    )

    companion object {
        private const val GROUP_KEY = "com.banditsoft.movienight.NOTIFICATIONS"
        private const val MAX_INDIVIDUAL_ALERTS = 5

        private val httpClient = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(15, TimeUnit.SECONDS)
            .build()

        fun pollOnce(context: Context): PollOutcome {
            val appContext = context.applicationContext
            val prefs = AppPrefs(appContext)
            val serverUrl = prefs.serverUrl ?: return PollOutcome.Skipped
            val token = prefs.authToken ?: return PollOutcome.Skipped

            if (!NotificationScheduler.hasNotificationPermission(appContext)) {
                return PollOutcome.Skipped
            }

            NotificationScheduler.ensureChannel(appContext)

            val request = Request.Builder()
                .url("$serverUrl/api/notifications?unread_only=true&limit=20")
                .header("Authorization", "Bearer $token")
                .header("Accept", "application/json")
                .get()
                .build()

            return try {
                httpClient.newCall(request).execute().use { response ->
                    if (response.code == 401) {
                        prefs.clearSession()
                        NotificationScheduler.syncSchedule(appContext)
                        return PollOutcome.Unauthorized
                    }
                    if (!response.isSuccessful) {
                        return PollOutcome.Error("HTTP ${response.code}")
                    }

                    val bodyStr = response.body?.string().orEmpty()
                    val json = JSONObject(bodyStr)
                    val unreadCount = json.optInt("unread_count", 0)
                    val itemsArray = json.optJSONArray("items")

                    val items = mutableListOf<RemoteNotification>()
                    if (itemsArray != null) {
                        for (i in 0 until itemsArray.length()) {
                            val obj = itemsArray.optJSONObject(i) ?: continue
                            val id = obj.optLong("id", -1L)
                            if (id <= 0L) continue
                            items.add(
                                RemoteNotification(
                                    id = id,
                                    title = obj.optString("title").ifBlank { "Movie Night" },
                                    body = obj.optString("body"),
                                    link = obj.optString("link").ifBlank { "/notifications" }
                                )
                            )
                        }
                    }

                    val maxId = items.maxOfOrNull { it.id } ?: 0L
                    val lastId = prefs.lastNotifiedId

                    // First run: record existing unread IDs without flooding the user with old alerts
                    if (lastId == AppPrefs.UNINITIALIZED_ID) {
                        prefs.lastNotifiedId = maxId
                        return PollOutcome.Success(
                            postedCount = 0,
                            unreadCount = unreadCount,
                            initializedHighWater = true
                        )
                    }

                    val fresh = items.filter { it.id > lastId }.sortedBy { it.id }
                    if (fresh.isEmpty()) {
                        return PollOutcome.Success(
                            postedCount = 0,
                            unreadCount = unreadCount,
                            initializedHighWater = false
                        )
                    }

                    val toDisplay = if (fresh.size > MAX_INDIVIDUAL_ALERTS) {
                        fresh.takeLast(MAX_INDIVIDUAL_ALERTS)
                    } else {
                        fresh
                    }

                    for (notif in toDisplay) {
                        postNotification(appContext, notif)
                    }

                    prefs.lastNotifiedId = maxOf(lastId, maxId)
                    PollOutcome.Success(
                        postedCount = toDisplay.size,
                        unreadCount = unreadCount,
                        initializedHighWater = false
                    )
                }
            } catch (e: Exception) {
                PollOutcome.Error(e.localizedMessage ?: "Network error")
            }
        }

        @SuppressLint("MissingPermission")
        private fun postNotification(context: Context, item: RemoteNotification) {
            if (!NotificationScheduler.hasNotificationPermission(context)) return

            val openIntent = Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
                putExtra(MainActivity.EXTRA_TARGET_PATH, item.link)
            }

            val notificationId = (item.id and 0x7FFFFFFFL).toInt().coerceAtLeast(1)
            val pendingIntent = PendingIntent.getActivity(
                context,
                notificationId,
                openIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            val builder = NotificationCompat.Builder(context, NotificationScheduler.CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_notification)
                .setContentTitle(item.title)
                .setContentText(item.body)
                .setStyle(NotificationCompat.BigTextStyle().bigText(item.body))
                .setPriority(NotificationCompat.PRIORITY_DEFAULT)
                .setAutoCancel(true)
                .setGroup(GROUP_KEY)
                .setContentIntent(pendingIntent)

            NotificationManagerCompat.from(context).notify(notificationId, builder.build())
        }
    }
}
