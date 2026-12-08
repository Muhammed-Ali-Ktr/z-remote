package app.zremote.z_remote

import android.content.pm.PackageManager
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val localNetwork = "android.permission.ACCESS_LOCAL_NETWORK"
    private val requestId = 7101
    private val pending = mutableListOf<MethodChannel.Result>()

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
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
        if (requestCode == requestId) {
            val allowed = grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED
            pending.forEach { it.success(allowed) }
            pending.clear()
        }
    }
}
