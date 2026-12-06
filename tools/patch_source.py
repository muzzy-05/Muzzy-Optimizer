from pathlib import Path
import sys
root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')

def rep(rel, old, new, *, required=True):
    p = root / rel
    s = p.read_text()
    # Avoid reinserting multi-line replacement blocks that contain the old anchor.
    if old in new and new in s:
        return
    if old not in s:
        if new in s:
            return
        if required:
            raise SystemExit(f'Patch anchor missing in {rel}: {old[:90]!r}')
        return
    p.write_text(s.replace(old, new))

# App identity/version.
rep('app/build.gradle.kts', 'applicationId = "com.aistudio.rtzene.kxmpzq"', 'applicationId = "com.muzzy.optimizer"')
rep('app/build.gradle.kts', 'versionCode = 1\n    versionName = "1.0"', 'versionCode = 2\n    versionName = "1.1"')

# Use a device-aware peak refresh preference rather than forcing a fixed 120Hz minimum.
repo = 'app/src/main/java/com/example/data/repository/OptimizerRepository.kt'
rep(repo, 'targetRefreshHz = 120,', 'targetRefreshHz = -1,')
rep(repo, 'targetRefreshHz = 90,', 'targetRefreshHz = -1,')
rep(repo,
    'description = "Snappier UI transitions (0.5x animation scale via Shizuku), cache trim, and high refresh preference when supported.",',
    'description = "Snappier UI transitions, cache trim, and the highest refresh mode reported by this display.",')
rep(repo,
    'description = "Enables Do Not Disturb focus, clears app cache, prioritizes high refresh rate when supported, and sets 0.5x transition scale.",',
    'description = "Enables Do Not Disturb focus, trims this app cache, and prefers the highest refresh mode reported by this display.",')
rep(repo,
    'description = "Sets `min_refresh_rate` to your display\'s highest supported mode when hardware supports >60Hz (auto-detected).",',
    'description = "Sets the peak refresh preference to the highest display mode detected by Android, if above 60Hz.",')
rep(repo, 'executeCommand = "settings put system min_refresh_rate 120.0",', 'executeCommand = "AUTO_MAX_SUPPORTED_REFRESH",')
rep(repo, 'revertCommand = "settings delete system min_refresh_rate",', 'revertCommand = "settings delete system peak_refresh_rate",')

# Resolve Max to the real supported mode and leave adaptive minimum refresh untouched.
vm = 'app/src/main/java/com/example/ui/MuzzyViewModel.kt'
old = '''                if (profile.targetRefreshHz > 0) {
                    if (hw.supportedRefreshHz.contains(profile.targetRefreshHz)) {
                        val prevRate = readSystemSetting("min_refresh_rate", "null")
                        val targetRate = profile.targetRefreshHz.toString()
                        val res = shizukuBridge.executeCommand("settings put system min_refresh_rate $targetRate")
                        if (res.executed && res.exitCode == 0) {
                            repository.recordModifiedSetting(
                                settingKey = "min_refresh_rate",
                                namespace = "system",
                                displayLabel = "Min Refresh Rate (${profile.name})",
                                previousValue = prevRate,
                                appliedValue = targetRate,
                                category = "Display"
                            )
                            steps.add("Refresh=${targetRate}Hz")
                        }
                    } else {
                        steps.add("${profile.targetRefreshHz}Hz unsupported (max ${hw.supportedRefreshHz.maxOrNull() ?: 60}Hz)")
                    }
                }
'''
new = '''                val requestedRefreshHz = when {
                    profile.targetRefreshHz == -1 -> hw.supportedRefreshHz.maxOrNull() ?: 60
                    profile.targetRefreshHz > 0 -> profile.targetRefreshHz
                    else -> 0
                }
                if (requestedRefreshHz > 0) {
                    if (hw.supportedRefreshHz.contains(requestedRefreshHz)) {
                        val prevRate = readSystemSetting("peak_refresh_rate", "null")
                        val targetRate = requestedRefreshHz.toString()
                        val res = shizukuBridge.executeCommand("settings put system peak_refresh_rate $targetRate")
                        if (res.executed && res.exitCode == 0) {
                            repository.recordModifiedSetting(
                                settingKey = "peak_refresh_rate",
                                namespace = "system",
                                displayLabel = "Peak Refresh Preference (${profile.name})",
                                previousValue = prevRate,
                                appliedValue = targetRate,
                                category = "Display"
                            )
                            steps.add("Peak refresh preference=${targetRate}Hz")
                        } else {
                            steps.add("Refresh preference not applied: ${res.stderr.ifBlank { "permission or OEM restriction" }}")
                        }
                    } else {
                        steps.add("${requestedRefreshHz}Hz unsupported (max ${hw.supportedRefreshHz.maxOrNull() ?: 60}Hz)")
                    }
                }
'''
rep(vm, old, new)
rep(vm, 'readSystemSetting("min_refresh_rate", "null")', 'readSystemSetting("peak_refresh_rate", "null")')
rep(vm, 'settings put system min_refresh_rate $maxHz.0', 'settings put system peak_refresh_rate $maxHz.0')
rep(vm, 'settingKey = "min_refresh_rate"', 'settingKey = "peak_refresh_rate"')
rep(vm, '"Duration %ds | Avg UI FPS %.1f (Min %.1f) | Peak Temp %.1f°C",', '"Duration %ds | Avg Muzzy UI FPS %.1f (Min %.1f) | Peak Temp %.1f°C",')

# Make the custom profile chooser reflect modes Android actually reports.
opt = 'app/src/main/java/com/example/ui/screens/OptimizeScreen.kt'
rep(opt, 'var targetHz by remember(existing) { mutableIntStateOf(existing?.targetRefreshHz ?: 90) }',
    'var targetHz by remember(existing) { mutableIntStateOf(existing?.targetRefreshHz ?: -1) }')
rep(opt, '''                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        listOf(0, 60, 90, 120).forEach { hz ->
                            FilterChip(
                                selected = targetHz == hz,
                                onClick = { targetHz = hz },
                                label = { Text(if (hz == 0) "Auto" else "${hz}Hz") }
                            )
                        }
                    }
''', '''                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        (listOf(0, -1) + telemetry.supportedRefreshHz.distinct().sorted()).distinct().forEach { hz ->
                            FilterChip(
                                selected = targetHz == hz,
                                onClick = { targetHz = hz },
                                label = { Text(when (hz) { 0 -> "Auto"; -1 -> "Max"; else -> "${hz}Hz" }) }
                            )
                        }
                    }
                    Text(
                        "Detected modes: ${telemetry.supportedRefreshHz.joinToString(" / ")} Hz. Max uses the highest detected mode; it does not unlock unsupported refresh rates.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
''')

# Explain that measured FPS is Muzzy's own UI, not Free Fire or another game.
dash = 'app/src/main/java/com/example/ui/screens/DashboardScreen.kt'
rep(dash, 'text = "Actual App UI FPS vs Display Refresh Rate",',
    'text = "Muzzy UI frame rate (not in-game FPS) vs display refresh rate",')
rep(dash, 'label = "ACTUAL APP UI FPS",', 'label = "MUZZY APP UI FPS",')

# Keep system packages protected from disable/force-stop; disabled system packages can still be re-enabled.
old = '''        if (app.isProtectedCritical) {
            _bannerMessage.value = "${app.label} is a critical system package and is protected."
            return
        }
        viewModelScope.launch {
            val cmd = if (enable) {
'''
new = '''        if (app.isProtectedCritical || (!enable && app.isSystemApp)) {
            _bannerMessage.value = if (app.isProtectedCritical) {
                "${app.label} is a critical system package and is protected."
            } else {
                "Disabling system apps is blocked to protect Android. Use App Info for its official settings."
            }
            return
        }
        viewModelScope.launch {
            val cmd = if (enable) {
'''
rep(vm, old, new)
rep(vm, '''    fun forceStopPackage(app: InstalledAppInfo) {
        if (app.isProtectedCritical) {
            _bannerMessage.value = "${app.label} is protected."
            return
        }
''', '''    fun forceStopPackage(app: InstalledAppInfo) {
        if (app.isProtectedCritical || app.isSystemApp) {
            _bannerMessage.value = "System apps are protected from force-stop in Muzzy Optimizer."
            return
        }
''')
apps = 'app/src/main/java/com/example/ui/screens/AppsScreen.kt'
rep(apps, 'if (!app.isProtectedCritical) {', 'if (!app.isProtectedCritical && !app.isSystemApp) {')
rep(apps, '''                    } else {
                        Row(
                            modifier = Modifier
                                .weight(1.6f)
''', '''                    } else if (app.isSystemApp && !app.isProtectedCritical && !app.isEnabled) {
                        Button(
                            onClick = { pendingConfirm = app to PendingAppAction.ENABLE },
                            enabled = shizukuStatus.isReadyForExecution,
                            modifier = Modifier.weight(1f)
                        ) { Text("Enable") }
                        Text("System app • disable is blocked", style = MaterialTheme.typography.labelSmall)
                    } else {
                        Row(
                            modifier = Modifier
                                .weight(1.6f)
''')

# Move cache file I/O off the UI thread; refresh telemetry after returning to the ViewModel coroutine.
tele = 'app/src/main/java/com/example/telemetry/HardwareTelemetryMonitor.kt'
rep(tele, 'import kotlinx.coroutines.flow.MutableStateFlow',
    'import kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.withContext\nimport kotlinx.coroutines.flow.MutableStateFlow')
rep(tele, '''    fun clearLocalAppCache(): Long {
        val before = dirSizeBytes(appContext.cacheDir)
        deleteChildren(appContext.cacheDir)
        val after = dirSizeBytes(appContext.cacheDir)
        refreshSnapshot()
        return ((before - after).coerceAtLeast(0L)) / 1024L
    }
''', '''    suspend fun clearLocalAppCache(): Long = withContext(Dispatchers.IO) {
        val before = dirSizeBytes(appContext.cacheDir)
        deleteChildren(appContext.cacheDir)
        val after = dirSizeBytes(appContext.cacheDir)
        ((before - after).coerceAtLeast(0L)) / 1024L
    }
''')
rep(vm, '''            val freedKb = telemetryMonitor.clearLocalAppCache()
            repository.logOptimization(
''', '''            val freedKb = telemetryMonitor.clearLocalAppCache()
            telemetryMonitor.refreshSnapshot()
            repository.logOptimization(
''')
rep(vm, '''                val freed = telemetryMonitor.clearLocalAppCache()
                _scriptLog.appendLine("[OK] Local cache cleared: $freed KB freed.")
''', '''                val freed = telemetryMonitor.clearLocalAppCache()
                telemetryMonitor.refreshSnapshot()
                _scriptLog.appendLine("[OK] Local cache cleared: $freed KB freed.")
''')

# ShizukuProvider was missing: without it the Shizuku binder cannot reliably be delivered to this app.
manifest = 'app/src/main/AndroidManifest.xml'
rep(manifest, '''    <application
''', '''    <application
''')
rep(manifest, '''        android:theme="@style/Theme.MuzzyOptimizer.Splash">

        <activity
''', '''        android:theme="@style/Theme.MuzzyOptimizer.Splash">

        <provider
            android:name="rikka.shizuku.ShizukuProvider"
            android:authorities="${applicationId}.shizuku"
            android:multiprocess="false"
            android:enabled="true"
            android:exported="true"
            android:permission="android.permission.INTERACT_ACROSS_USERS_FULL" />

        <activity
''')

# Make the command preview for auto refresh honest.
scripts = 'app/src/main/java/com/example/ui/screens/ScriptsScreen.kt'
rep(scripts, 'text = "CMD: ${script.executeCommand}",',
    'text = if (script.executeCommand == "AUTO_MAX_SUPPORTED_REFRESH") "CMD: Set peak refresh preference to the highest detected display mode" else "CMD: ${script.executeCommand}",')

rep('app/src/main/res/values/strings.xml', 'ULTIMATE GAMING &amp; ADB CONTROL SUITE',
    'DEVICE-AWARE GAMING &amp; ADB CONTROL SUITE')

# Replace the AI Studio template README with project-specific setup and capability notes.
readme = root / 'README.md'
readme.write_text('''# Muzzy Optimizer

An Android device diagnostics and optimization app built with Kotlin and Jetpack Compose.

## Features
- Device dashboard: memory, battery temperature, Android thermal status, storage, network state, display modes, and Muzzy app UI frame pacing. The UI frame meter is not an in-game FPS meter.
- Device-aware profiles: balanced, performance, gaming, and battery saver. Peak refresh preferences use only display modes reported by Android.
- Shizuku bridge: optional ADB/shell-level operations after the user starts Shizuku and grants this app permission.
- Scripts: cache trimming, idle-process trim request, display preference, and read-only thermal diagnostics.
- App manager: view launchable apps; disabling and force-stopping system apps are blocked.
- Restore Center: records supported setting changes and can restore previous values.

## Requirements
- Android 7.0 (API 24) or newer.
- Shizuku is optional; features that require it remain unavailable until the user explicitly grants permission.
- No root is required for the documented Shizuku/ADB features. Android and OEM restrictions still apply.

## Build
Open this project in Android Studio or run `./gradlew :app:assembleDebug` with JDK 17 and the Android SDK installed.

## Important limitations
- The app cannot unlock hardware refresh rates or guarantee a specific game FPS.
- The frame-rate graph measures this app's own UI rendering only.
- Thermal safeguards are never disabled. Some system settings are blocked by Android or the device manufacturer.
- Shizuku running with ADB privileges is not root; some operations will be unavailable.
''', encoding='utf-8')

print('Muzzy Optimizer source patch completed')
