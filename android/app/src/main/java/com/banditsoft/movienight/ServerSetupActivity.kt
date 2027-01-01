package com.banditsoft.movienight

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.View
import android.view.inputmethod.EditorInfo
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import com.banditsoft.movienight.databinding.ActivityServerSetupBinding
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class ServerSetupActivity : AppCompatActivity() {

    private lateinit var binding: ActivityServerSetupBinding
    private lateinit var prefs: AppPrefs
    private val uiScope = CoroutineScope(SupervisorJob() + Dispatchers.Main)

    private val httpClient = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .followRedirects(true)
        .build()

    private var suppressSwitchListener = false

    private val notificationPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        suppressSwitchListener = true
        if (granted) {
            prefs.notificationsEnabled = true
            binding.notificationsSwitch.isChecked = true
            NotificationScheduler.syncSchedule(this)
            showPollStatus("Background notifications enabled (checks every ~15 min).", isError = false)
        } else {
            prefs.notificationsEnabled = false
            binding.notificationsSwitch.isChecked = false
            NotificationScheduler.syncSchedule(this)
            showPollStatus("Notification permission denied. Enable it in Android App Info to receive alerts.", isError = true)
        }
        suppressSwitchListener = false
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityServerSetupBinding.inflate(layoutInflater)
        setContentView(binding.root)

        prefs = AppPrefs(this)

        ViewCompat.setOnApplyWindowInsetsListener(binding.rootContainer) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())
            view.updatePadding(left = bars.left, top = bars.top, right = bars.right, bottom = bars.bottom)
            insets
        }

        val existingUrl = prefs.serverUrl
        if (!existingUrl.isNullOrBlank()) {
            binding.setupTitle.text = getString(R.string.settings_title)
            binding.setupSubtitle.text = getString(R.string.settings_subtitle)
            binding.urlInput.setText(existingUrl)
            binding.urlInput.setSelection(existingUrl.length)
            binding.cancelButton.visibility = View.VISIBLE
        }

        binding.versionText.text = "Movie Night Android v${BuildConfig.VERSION_NAME}"

        binding.connectButton.setOnClickListener { validateAndConnect() }
        binding.urlInput.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_GO || actionId == EditorInfo.IME_ACTION_DONE) {
                validateAndConnect()
                true
            } else {
                false
            }
        }

        binding.cancelButton.setOnClickListener {
            finish()
        }

        setupNotificationControls()
    }

    override fun onDestroy() {
        super.onDestroy()
        uiScope.cancel()
    }

    private fun setupNotificationControls() {
        updateSessionStatus()

        binding.notificationsSwitch.isChecked = prefs.notificationsEnabled && hasNotificationPermission()
        binding.notificationsSwitch.setOnCheckedChangeListener { _, isChecked ->
            if (suppressSwitchListener) return@setOnCheckedChangeListener
            if (isChecked) {
                if (hasNotificationPermission()) {
                    prefs.notificationsEnabled = true
                    NotificationScheduler.syncSchedule(this)
                    showPollStatus("Background notifications enabled (checks every ~15 min).", isError = false)
                } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                }
            } else {
                prefs.notificationsEnabled = false
                NotificationScheduler.syncSchedule(this)
                showPollStatus("Background notifications disabled.", isError = false)
            }
        }

        binding.checkNowButton.setOnClickListener {
            val server = prefs.serverUrl
            val token = prefs.authToken
            if (server.isNullOrBlank()) {
                showPollStatus("Connect to a server first.", isError = true)
                return@setOnClickListener
            }
            if (token.isNullOrBlank()) {
                showPollStatus("Sign in inside Movie Night first so the app can sync your session.", isError = true)
                return@setOnClickListener
            }
            if (!hasNotificationPermission()) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                }
                return@setOnClickListener
            }

            binding.checkNowButton.isEnabled = false
            showPollStatus("Checking server for unread notifications…", isError = false)

            uiScope.launch {
                val result = withContext(Dispatchers.IO) {
                    NotificationPollWorker.pollOnce(applicationContext)
                }
                binding.checkNowButton.isEnabled = true
                updateSessionStatus()
                when (result) {
                    is NotificationPollWorker.PollOutcome.Success -> {
                        val msg = when {
                            result.postedCount > 0 ->
                                "Posted ${result.postedCount} new notification(s) (${result.unreadCount} unread total)."
                            result.initializedHighWater ->
                                "Synced notification baseline (${result.unreadCount} existing unread). Future alerts will appear automatically."
                            else ->
                                "Connected! No new notifications since last check (${result.unreadCount} unread)."
                        }
                        showPollStatus(msg, isError = false)
                    }
                    NotificationPollWorker.PollOutcome.Unauthorized ->
                        showPollStatus("Session expired. Sign in again inside Movie Night.", isError = true)
                    is NotificationPollWorker.PollOutcome.Error ->
                        showPollStatus("Check failed: ${result.message}", isError = true)
                    NotificationPollWorker.PollOutcome.Skipped ->
                        showPollStatus("Connect to a server and sign in first.", isError = true)
                }
            }
        }
    }

    private fun updateSessionStatus() {
        val isConnected = !prefs.serverUrl.isNullOrBlank()
        val hasToken = !prefs.authToken.isNullOrBlank()

        binding.sessionStatusText.visibility = if (isConnected) View.VISIBLE else View.GONE
        binding.checkNowButton.visibility = if (isConnected && hasToken) View.VISIBLE else View.GONE

        if (isConnected) {
            binding.sessionStatusText.text = getString(
                if (hasToken) R.string.notif_status_signed_in else R.string.notif_status_signed_out
            )
            binding.sessionStatusText.setTextColor(
                ContextCompat.getColor(this, if (hasToken) R.color.success_green else R.color.text_muted)
            )
        }
    }

    private fun hasNotificationPermission(): Boolean {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return true
        return ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.POST_NOTIFICATIONS
        ) == PackageManager.PERMISSION_GRANTED
    }

    private fun validateAndConnect() {
        val raw = binding.urlInput.text?.toString().orEmpty()
        val normalized = AppPrefs.normalizeServerUrl(raw)
        if (normalized == null) {
            showError("Enter a valid server URL, e.g. https://movies.example.com or http://192.168.1.50:3001")
            return
        }

        setLoading(true)
        hideError()

        uiScope.launch {
            val check = withContext(Dispatchers.IO) { checkServerHealth(normalized) }
            setLoading(false)

            if (check.ok) {
                prefs.serverUrl = normalized
                NotificationScheduler.syncSchedule(this@ServerSetupActivity)
                val intent = Intent(this@ServerSetupActivity, MainActivity::class.java).apply {
                    flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
                    putExtra(MainActivity.EXTRA_RELOAD_SERVER, true)
                }
                startActivity(intent)
                finish()
            } else {
                showError(check.error ?: "Could not connect to server.")
            }
        }
    }

    private data class HealthResult(val ok: Boolean, val error: String? = null)

    private fun checkServerHealth(baseUrl: String): HealthResult {
        return try {
            val req = Request.Builder()
                .url("$baseUrl/api/health")
                .header("Accept", "application/json")
                .get()
                .build()

            httpClient.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) {
                    return HealthResult(false, "Server responded with HTTP ${resp.code}. Make sure this is a Movie Night URL.")
                }
                val body = resp.body?.string().orEmpty()
                val json = try {
                    JSONObject(body)
                } catch (_: Exception) {
                    return HealthResult(false, "Connected, but /api/health did not return Movie Night JSON.")
                }
                if (json.optString("status") != "healthy") {
                    return HealthResult(false, "Server health check returned unexpected status.")
                }
                HealthResult(true)
            }
        } catch (e: Exception) {
            HealthResult(false, e.localizedMessage ?: "Connection failed. Check URL and network.")
        }
    }

    private fun setLoading(loading: Boolean) {
        binding.connectButton.isEnabled = !loading
        binding.connectButton.text = getString(if (loading) R.string.setup_connecting else R.string.setup_connect)
        binding.urlInput.isEnabled = !loading
        binding.progressBar.visibility = if (loading) View.VISIBLE else View.GONE
    }

    private fun showError(message: String) {
        binding.errorText.text = message
        binding.errorText.visibility = View.VISIBLE
    }

    private fun hideError() {
        binding.errorText.visibility = View.GONE
    }

    private fun showPollStatus(message: String, isError: Boolean) {
        binding.pollStatusText.text = message
        binding.pollStatusText.setTextColor(
            ContextCompat.getColor(this, if (isError) R.color.error_red else R.color.text_secondary)
        )
        binding.pollStatusText.visibility = View.VISIBLE
    }
}
