# DOT Launcher 0.1 prototype
Native Java Home activity, minimum API 24 (Android 7). Shows available RAM and launches installed apps. No background service, GMS, external UI library or privileged permission. Stock firmware may restrict third-party APKs. Not yet hardware-tested.
Build using JDK 17, Gradle 8.9 and Android SDK platform 35:
```sh
cd apps/DOTLauncher
gradle assembleDebug
```
APK: app/build/outputs/apk/debug/app-debug.apk. This is not a firmware image. Keep the original Home app installed.
