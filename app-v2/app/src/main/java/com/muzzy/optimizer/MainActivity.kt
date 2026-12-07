package com.muzzy.optimizer

import android.app.Activity
import android.os.Bundle
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.widget.*
import android.graphics.Color
import android.graphics.Typeface
import android.content.Context
import android.content.pm.PackageManager
import android.view.Display
import rikka.shizuku.Shizuku
import java.io.File
import java.util.concurrent.Executors

class MainActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private lateinit var status: TextView
    private lateinit var output: TextView
    private lateinit var root: LinearLayout
    private val prefs by lazy { getSharedPreferences("safe_backup", Context.MODE_PRIVATE) }
    private val requestCode = 701
    private val permissionListener = Shizuku.OnRequestPermissionResultListener { code, result ->
        if (code == requestCode) {
            setStatus(if (result == PackageManager.PERMISSION_GRANTED) "Shizuku permission granted" else "Shizuku permission denied")
            refreshStatus()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Shizuku.addRequestPermissionResultListener(permissionListener)
        if (isExpired()) {
            showExpiredScreen()
            return
        }
        buildUi()
        refreshStatus()
    }

    private fun isExpired(): Boolean {
        val now = java.util.Calendar.getInstance()
        val expiry = java.util.Calendar.getInstance().apply {
            set(2027, java.util.Calendar.JUNE, 1, 23, 59, 59)
            set(java.util.Calendar.MILLISECOND, 999)
        }
        return now.after(expiry)
    }

    private fun showExpiredScreen() {
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(28, 32, 28, 32)
            setBackgroundColor(Color.rgb(12, 13, 24))
        }
        page.addView(text("MUZZY OPTIMIZER 1.0", 24, Color.WHITE, true))
        page.addView(text("This version expired on 1 June 2027.", 16, Color.LTGRAY, true))
        page.addView(text("Install Muzzy Optimizer 2.0 when its official release is available. This app does not update itself.", 13, Color.GRAY, false))
        setContentView(page)
    }

    override fun onDestroy() {
        Shizuku.removeRequestPermissionResultListener(permissionListener)
        io.shutdown()
        super.onDestroy()
    }

    private fun buildUi() {
        root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(22, 24, 22, 24); setBackgroundColor(Color.rgb(12, 13, 24)) }
        val scroll = ScrollView(this)
        val content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val title = text("MUZZY OPTIMIZER", 26, Color.WHITE, true)
        content.addView(title)
        content.addView(text("ULTIMATE • DEVICE CONTROL CENTER", 11, Color.rgb(180, 145, 255), true))
        status = text("Checking Shizuku…", 14, Color.LTGRAY, true)
        content.addView(panel(status))
        content.addView(section("DEVICE MONITOR"))
        content.addView(text(deviceInfo(), 14, Color.LTGRAY, false))
        content.addView(section("SHIZUKU / ADB ENGINE"))
        content.addView(action("Request Shizuku permission") { requestShizuku() })
        content.addView(action("Check shell connection") { runShell("id && getprop ro.build.version.release && getprop ro.product.model") })
        content.addView(section("PERFORMANCE TOOLS"))
        content.addView(action("Balanced profile • animations 0.5x") { applyAnimations("0.5") })
        content.addView(action("Fast UI profile • animations off") { applyAnimations("0") })
        content.addView(action("Restore animation defaults") { restoreAnimations() })
        content.addView(action("Read display modes & refresh settings") { readDisplay() })
        content.addView(action("Read memory / storage / battery") { runShell("cat /proc/meminfo | head -n 6; df -h /data; dumpsys battery | grep -E 'level|temperature|status'") })
        content.addView(section("TOOLS CENTER"))
        content.addView(action("List third-party packages") { runShell("pm list packages -3") })
        content.addView(action("Network diagnostics") { runShell("ip route; ping -c 3 1.1.1.1") })
        content.addView(action("Read animation settings") { runShell("settings get global window_animation_scale; settings get global transition_animation_scale; settings get global animator_duration_scale") })
        content.addView(action("Backup current animation settings") { backupAnimations() })
        content.addView(action("Restore saved animation backup") { restoreBackup() })
        content.addView(section("COMMAND OUTPUT / LOG"))
        output = text("Ready. Grant Shizuku permission to enable shell tools.", 12, Color.rgb(210,210,220), false)
        content.addView(panel(output))
        content.addView(text("No-root limits apply. No fake FPS unlocks: game FPS depends on device, game support and thermal limits.", 11, Color.GRAY, false))
        scroll.addView(content); root.addView(scroll); setContentView(root)
    }

    private fun text(value: String, size: Int, color: Int, bold: Boolean): TextView = TextView(this).apply {
        text = value; textSize = size.toFloat(); setTextColor(color); setPadding(2, 8, 2, 8)
        if (bold) typeface = Typeface.DEFAULT_BOLD
    }
    private fun section(value: String) = text(value, 14, Color.rgb(187, 145, 255), true).apply { setPadding(2, 22, 2, 8) }
    private fun panel(view: View): LinearLayout = LinearLayout(this).apply {
        setPadding(14, 10, 14, 10); setBackgroundColor(Color.rgb(29, 27, 48)); addView(view)
        val lp = LinearLayout.LayoutParams(-1, -2); lp.setMargins(0, 12, 0, 12); layoutParams = lp
    }
    private fun action(label: String, click: () -> Unit) = Button(this).apply {
        text = label; isAllCaps = false; textSize = 14f; setTextColor(Color.WHITE)
        setBackgroundColor(Color.rgb(83, 48, 135)); setOnClickListener { click() }
        val lp = LinearLayout.LayoutParams(-1, -2); lp.setMargins(0, 5, 0, 5); layoutParams = lp
    }
    private fun deviceInfo(): String {
        val dm = resources.displayMetrics
        val modes = if (Build.VERSION.SDK_INT >= 23) windowManager.defaultDisplay.supportedModes.joinToString { "${it.physicalWidth}×${it.physicalHeight} @ ${it.refreshRate}Hz" } else "Not available"
        val am = getSystemService(ACTIVITY_SERVICE) as android.app.ActivityManager
        val mi = android.app.ActivityManager.MemoryInfo(); am.getMemoryInfo(mi)
        return "Model: ${Build.MANUFACTURER} ${Build.MODEL}\nAndroid: ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})\nScreen: ${dm.widthPixels}×${dm.heightPixels}\nSupported display modes: $modes\nAvailable RAM: ${mi.availMem / 1048576} MB / ${mi.totalMem / 1048576} MB"
    }
    private fun setStatus(s: String) { status.text = s }
    private fun refreshStatus() {
        try {
            val granted = Shizuku.pingBinder() && Shizuku.checkSelfPermission() == android.content.pm.PackageManager.PERMISSION_GRANTED
            setStatus(if (granted) "● SHIZUKU CONNECTED • permission granted" else if (Shizuku.pingBinder()) "● Shizuku running • permission needed" else "○ Shizuku not connected / not running")
        } catch (_: Exception) { setStatus("○ Shizuku unavailable") }
    }
    private fun requestShizuku() {
        try {
            if (!Shizuku.pingBinder()) { setStatus("Start Shizuku first, then retry"); return }
            if (Shizuku.isPreV11()) { setStatus("Update Shizuku to a supported version"); return }
            if (Shizuku.checkSelfPermission() == android.content.pm.PackageManager.PERMISSION_GRANTED) { setStatus("Permission already granted"); return }
            Shizuku.requestPermission(requestCode)
        } catch (e: Exception) { setStatus("Shizuku error: ${e.message}") }
    }
    private fun runShell(command: String) {
        if (!hasShizuku()) return
        setStatus("Running safe diagnostic…")
        io.execute {
            val result = try {
                val p = Shizuku.newProcess(arrayOf("sh", "-c", command), null, null)
                val out = p.inputStream.bufferedReader().readText()
                val err = p.errorStream.bufferedReader().readText()
                val code = p.waitFor()
                "exit=$code\n$out\n$err"
            } catch (e: Exception) { "ERROR: ${e.javaClass.simpleName}: ${e.message}" }
            main.post { output.text = result.takeLast(12000); setStatus("Command finished") }
        }
    }
    private fun hasShizuku(): Boolean {
        return try {
            if (!Shizuku.pingBinder()) { setStatus("Shizuku is not running"); false }
            else if (Shizuku.checkSelfPermission() != android.content.pm.PackageManager.PERMISSION_GRANTED) { setStatus("Grant Shizuku permission first"); false }
            else true
        } catch (e: Exception) { setStatus("Shizuku unavailable: ${e.message}"); false }
    }
    private fun applyAnimations(value: String) {
        val v = if (value == "0") "0" else "0.5"
        runShell("settings put global window_animation_scale $v && settings put global transition_animation_scale $v && settings put global animator_duration_scale $v")
    }
    private fun restoreAnimations() {
        runShell("settings put global window_animation_scale 1 && settings put global transition_animation_scale 1 && settings put global animator_duration_scale 1")
    }
    private fun backupAnimations() {
        if (!hasShizuku()) return
        io.execute {
            try {
                val p = Shizuku.newProcess(arrayOf("sh", "-c", "settings get global window_animation_scale; settings get global transition_animation_scale; settings get global animator_duration_scale"), null, null)
                val lines = p.inputStream.bufferedReader().readLines(); p.waitFor()
                if (lines.size >= 3) {
                    prefs.edit().putString("wa", lines[0]).putString("ta", lines[1]).putString("ad", lines[2]).apply()
                    main.post { output.text = "Saved backup:\n${lines.take(3).joinToString("\n")}"; setStatus("Backup saved") }
                } else main.post { output.text = "Backup failed: unexpected output" }
            } catch (e: Exception) { main.post { output.text = "Backup error: ${e.message}" } }
        }
    }
    private fun restoreBackup() {
        val wa = prefs.getString("wa", null); val ta = prefs.getString("ta", null); val ad = prefs.getString("ad", null)
        if (wa == null || ta == null || ad == null) { output.text = "No saved backup yet."; return }
        val safe = listOf(wa, ta, ad).all { it.matches(Regex("[0-9]+(\\.[0-9]+)?")) }
        if (!safe) { output.text = "Backup values failed validation."; return }
        runShell("settings put global window_animation_scale $wa && settings put global transition_animation_scale $ta && settings put global animator_duration_scale $ad")
    }
    private fun readDisplay() {
        val modes = if (Build.VERSION.SDK_INT >= 23) windowManager.defaultDisplay.supportedModes.joinToString("\n") { "Mode ${it.modeId}: ${it.physicalWidth}×${it.physicalHeight} @ ${it.refreshRate}Hz" } else "Unsupported"
        output.text = modes + "\n\n" + deviceInfo()
    }
}
