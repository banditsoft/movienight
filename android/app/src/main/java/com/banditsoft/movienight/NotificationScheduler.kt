package com.banditsoft.movienight

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat
import androidx.work.Constraints
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import java.util.concurrent.TimeUnit

object NotificationScheduler {
    const val CHANNEL_ID = "movienight_updates"
    private const val PERIODIC_WORK_NAME = "movienight_notification_poll"
    private const val BASELINE_WORK_NAME = "movienight_notification_baseline"

    fun ensureChannel(context: Context) {
        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (manager.getNotificationChannel(CHANNEL_ID) != null) return

        val channel = NotificationChannel(
            CHANNEL_ID,
            context.getString(R.string.notif_channel_name),
            NotificationManager.IMPORTANCE_DEFAULT
        ).apply {
            description = context.getString(R.string.notif_channel_desc)
        }
        manager.createNotificationChannel(channel)
    }

    fun hasNotificationPermission(context: Context): Boolean {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return true
        return ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.POST_NOTIFICATIONS
        ) == PackageManager.PERMISSION_GRANTED
    }

    fun syncSchedule(context: Context) {
        val appContext = context.applicationContext
        val prefs = AppPrefs(appContext)
        val workManager = WorkManager.getInstance(appContext)

        val shouldRun = prefs.notificationsEnabled &&
            hasNotificationPermission(appContext) &&
            !prefs.serverUrl.isNullOrBlank() &&
            !prefs.authToken.isNullOrBlank()

        if (!shouldRun) {
            workManager.cancelUniqueWork(PERIODIC_WORK_NAME)
            workManager.cancelUniqueWork(BASELINE_WORK_NAME)
            return
        }

        ensureChannel(appContext)

        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()

        val periodicRequest = PeriodicWorkRequestBuilder<NotificationPollWorker>(
            15, TimeUnit.MINUTES
        )
            .setConstraints(constraints)
            .build()

        workManager.enqueueUniquePeriodicWork(
            PERIODIC_WORK_NAME,
            ExistingPeriodicWorkPolicy.KEEP,
            periodicRequest
        )

        // Initialize the high-water mark promptly after sign-in/enable so future alerts fire on the next poll
        if (prefs.lastNotifiedId == AppPrefs.UNINITIALIZED_ID) {
            val baselineRequest = OneTimeWorkRequestBuilder<NotificationPollWorker>()
                .setConstraints(constraints)
                .build()
            workManager.enqueueUniqueWork(
                BASELINE_WORK_NAME,
                ExistingWorkPolicy.KEEP,
                baselineRequest
            )
        }
    }
}
