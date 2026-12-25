package app.zremote.z_remote

import android.Manifest
import android.app.*
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.*
import okhttp3.*
import okio.ByteString.Companion.toByteString
import org.json.JSONObject
import java.util.concurrent.TimeUnit

/** Owns the microphone and its paired socket independently of the Flutter activity. */
class MicService : Service() {
    companion object {
        private const val CHANNEL = "zmic"
        private const val ID = 7103
        private const val STOP = "app.zremote.STOP_MIC"
        private val client = OkHttpClient.Builder()
            .followRedirects(false).followSslRedirects(false)
            .retryOnConnectionFailure(false).pingInterval(5, TimeUnit.SECONDS).build()
        var active = false
            private set
        var status = "Mikrofon kapalı"
            private set

        fun visible(context: Context): Boolean {
            val manager = context.getSystemService(NotificationManager::class.java)
            if (Build.VERSION.SDK_INT >= 26) {
                manager.createNotificationChannel(NotificationChannel(
                    CHANNEL, "Z Mic yayını", NotificationManager.IMPORTANCE_LOW))
                if (manager.getNotificationChannel(CHANNEL).importance == NotificationManager.IMPORTANCE_NONE) return false
            }
            return manager.areNotificationsEnabled()
        }
    }

    private val main = Handler(Looper.getMainLooper())
    private var socket: WebSocket? = null
    private var recorder: AudioRecord? = null
    private var wake: PowerManager.WakeLock? = null
    @Volatile private var ended = false
    private val timeout = Runnable { finish("Bilgisayardan yanıt alınamadı.") }
    private val heartbeat = object : Runnable {
        override fun run() {
            if (ended) return
            if (!visible(this@MicService) || !permitted()) {
                finish("Bildirim veya mikrofon izni kapatıldı.")
                return
            }
            socket?.send("""{"type":"state"}""")
            main.postDelayed(this, 2000)
        }
    }

    private fun permitted() = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED

    override fun onBind(intent: Intent?) = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == STOP || intent == null) {
            finish("Mikrofon kapalı")
            return START_NOT_STICKY
        }
        if (active || ended) return START_NOT_STICKY
        try {
            check(visible(this) && permitted())
            val origin = requireNotNull(intent.getStringExtra("origin"))
            val token = requireNotNull(intent.getStringExtra("token"))
            val request = Request.Builder().url("$origin/ws")
                .header("Authorization", "Bearer $token").build()
            val stop = PendingIntent.getService(this, ID, Intent(this, MicService::class.java)
                .setAction(STOP), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java),
                PendingIntent.FLAG_IMMUTABLE)
            @Suppress("DEPRECATION")
            val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL)
                          else Notification.Builder(this)
            if (Build.VERSION.SDK_INT >= 31) builder.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE)
            val notification = builder.setSmallIcon(android.R.drawable.ic_btn_speak_now)
                .setContentTitle("Z Mic • Mikrofon paylaşımı")
                .setContentText(request.url.host).setContentIntent(open)
                .setOngoing(true).setDeleteIntent(stop).setOnlyAlertOnce(true)
                .addAction(Notification.Action.Builder(null as android.graphics.drawable.Icon?, "Durdur", stop).build())
                .build()
            if (Build.VERSION.SDK_INT >= 30) startForeground(ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            else startForeground(ID, notification)
            active = true
            status = "Bağlanıyor…"
            wake = getSystemService(PowerManager::class.java)
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ZRemote:Mic").apply { acquire() }
            main.postDelayed(timeout, 10000)
            socket = client.newWebSocket(request, listener)
        } catch (_: Exception) {
            finish("Mikrofon başlatılamadı. İzinleri kontrol edin.")
        }
        return START_NOT_STICKY
    }

    private val listener = object : WebSocketListener() {
        override fun onOpen(ws: WebSocket, response: Response) {
            ws.send("""{"type":"mic_start"}""")
        }
        override fun onMessage(ws: WebSocket, text: String) {
            main.post {
                if (ended) return@post
                try {
                    val msg = JSONObject(text)
                    when (msg.optString("type")) {
                        "mic" -> {
                            if (!msg.isNull("error")) finish(msg.getString("error"))
                            else if (recorder == null) begin(ws)
                        }
                        "state" -> if (msg.optBoolean("paused")) finish("Bilgisayardan duraklatıldı.")
                        else if (recorder != null) {
                            main.removeCallbacks(timeout)
                            main.postDelayed(timeout, 10000)
                        }
                        "input_error" -> finish("Bilgisayar ses girişini açamadı.")
                    }
                } catch (_: Exception) { finish("Mikrofon başlatılamadı.") }
            }
        }
        override fun onClosing(ws: WebSocket, code: Int, reason: String) { lost() }
        override fun onFailure(ws: WebSocket, t: Throwable, response: Response?) { lost() }
        private fun lost() { main.post { finish("Ses bağlantısı kesildi.") } }
    }

    @Suppress("MissingPermission")
    private fun begin(ws: WebSocket) {
        check(permitted() && visible(this))
        val channel = AudioFormat.CHANNEL_IN_MONO
        val pcm = AudioFormat.ENCODING_PCM_16BIT
        val input = AudioRecord(MediaRecorder.AudioSource.MIC, 48000, channel, pcm,
            maxOf(7680, AudioRecord.getMinBufferSize(48000, channel, pcm)))
        recorder = input
        input.startRecording()
        check(input.recordingState == AudioRecord.RECORDSTATE_RECORDING)
        status = "Yayında · Durdurmak için dokunun"
        main.post(heartbeat)
        Thread({
            try {
                val frame = ByteArray(1921)
                frame[0] = 3
                while (!ended) {
                    val n = input.read(frame, 1, 1920)
                    if (ended || n <= 0) break
                    if (ws.queueSize() < 12000 && !ws.send(frame.toByteString(0, n + 1))) break
                }
            } catch (_: IllegalStateException) {
                // The recorder may be released while read() is returning.
            } finally {
                main.post { finish("Mikrofon durdu.") }
            }
        }, "ZMic PCM").start()
    }

    private fun finish(message: String) {
        if (ended) return
        ended = true
        main.removeCallbacksAndMessages(null)
        recorder?.let { runCatching { it.stop() }; it.release() }
        recorder = null
        socket?.cancel()
        socket = null
        wake?.let { if (it.isHeld) it.release() }
        active = false
        status = message
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() {
        finish("Mikrofon kapalı")
        super.onDestroy()
    }
}
