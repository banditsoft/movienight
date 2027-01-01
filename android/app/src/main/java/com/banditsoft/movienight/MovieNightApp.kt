package com.banditsoft.movienight

import android.app.Application

class MovieNightApp : Application() {
    override fun onCreate() {
        super.onCreate()
        NotificationScheduler.ensureChannel(this)
        NotificationScheduler.syncSchedule(this)
    }
}
