# Muzzy Optimizer Ultimate

A new Android project built independently of the reference ZIP.

## Implemented in this first build
- Live device/model/API and supported display-mode readout
- RAM information
- Shizuku binder detection and permission request
- Shizuku shell bridge for curated diagnostic commands
- Reversible animation profiles (0.5x / off / restore 1x)
- Animation settings backup and restore with input validation
- Package list, network diagnostics, battery/storage/memory diagnostics
- Command output and error reporting

## Safety and limitations
- This is a no-root utility. Shizuku must be running and permission must be granted for shell operations.
- No claim of forcing 120/144 FPS. Game FPS depends on the device, game whitelist, graphics settings and thermal limits.
- The first release does not kill system apps, alter thermal protections, bypass game security, or write undocumented vendor properties.
- Refresh-rate modes are displayed from Android's supported display modes; this version does not force a mode.
- Network ping requires the device/network to allow ICMP.
- Test on-device before relying on any setting changes.

## Build
Run `gradle :app:assembleDebug` from this directory with JDK 17 and Android SDK platform 35.
