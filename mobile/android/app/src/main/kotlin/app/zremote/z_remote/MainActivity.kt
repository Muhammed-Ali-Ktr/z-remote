package app.zremote.z_remote

import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val localNetwork = "android.permission.ACCESS_LOCAL_NETWORK"
    private val requestId = 7101
    private val pending = mutableListOf<MethodChannel.Result>()

    private var notificationResult: MethodChannel.Result? = null
    private var resumed = false
    override fun onResume() {
        super.onResume()
        resumed = true
    }
    override fun onPause() {
        resumed = false
        super.onPause()
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "app.zremote/mic")
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "status" -> result.success(mapOf("active" to MicService.active, "text" to MicService.status))
                    "notifications" -> {
                        val permission = "android.permission.POST_NOTIFICATIONS"
                        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(permission) != PackageManager.PERMISSION_GRANTED && notificationResult == null) {
                            notificationResult = result
                            requestPermissions(arrayOf(permission), 7102)
                        } else result.success(MicService.visible(this))
                    }
                    "start" -> {
                        val intent = Intent(this, MicService::class.java)
                            .putExtra("origin", call.argument<String>("origin"))
                            .putExtra("token", call.argument<String>("token"))
                        if (!resumed || MicService.active || !MicService.visible(this)) result.success(false)
                        else {
                            if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent)
                            else startService(intent)
                            result.success(true)
                        }
                    }
                    "stop" -> result.success(stopService(Intent(this, MicService::class.java)))
                    else -> result.notImplemented()
                }
            }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "app.zremote/network")
            .setMethodCallHandler { call, result ->
                when {
                    call.method != "requestAccess" -> result.notImplemented()
                    Build.VERSION.SDK_INT < 37 || applicationInfo.targetSdkVersion < 37 ||
                        checkSelfPermission(localNetwork) == PackageManager.PERMISSION_GRANTED -> result.success(true)
                    else -> {
                        pending.add(result)
                        if (pending.size == 1) requestPermissions(arrayOf(localNetwork), requestId)
                    }
                }
            }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 7102) {
            notificationResult?.success(grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED)
            notificationResult = null
        }
        if (requestCode == requestId) {
            val allowed = grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED
            pending.forEach { it.success(allowed) }
            pending.clear()
        }
    }
}
