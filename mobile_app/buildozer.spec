# buildozer.spec - Buildozer packaging configurations for Kivy Android app

[app]

# (str) Title of your application
title = AIRAG

# (str) Package name
package.name = airag

# (str) Package domain (needed for android package identifier)
package.domain = org.alimco

# (str) Source code directory
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,txt

# (list) List of exclusions using pattern matching
#source.exclude_patterns = license,images/*prefix*

# (str) Application version
version = 1.0.0

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy,requests,websocket-client,plyer,pillow,pyjnius

# (str) Custom source folders for requirements
# It should be all the folders where the source resources are.
#   kivy_install_dir = ../kivy
#requirements.source.kivy = ../kivy

# (list) Permissions
android.permissions = INTERNET, CAMERA

# (int) Target Android API, should be as high as possible.
android.api = 33

# (int) Minimum API your APK will support.
android.minapi = 21

# (str) Android NDK version to use
#android.ndk = 25b

# (str) Android SDK directory to use (if empty, it will be downloaded automatically)
#android.sdk_path = 

# (str) Android NDK directory to use (if empty, it will be downloaded automatically)
#android.ndk_path = 

# (bool) Use Android AAB packaging instead of APK (set to False for direct debug APKs)
android.aab = False

# (str) Supported orientations (one of landscape, sensorLandscape, portrait or all)
orientation = portrait

# (bool) Indicate if the screen should be kept on while running the app
#android.keep_screen_on = True

# (list) The Android archs to build for (e.g. armeabi-v7a, arm64-v8a)
android.archs = arm64-v8a, armeabi-v7a

# (str) Icon of the application
#icon.filename = %(source.dir)s/icon.png

# (str) Presplash of the application
#presplash.filename = %(source.dir)s/presplash.png

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with compiler output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = false, 1 = true)
warn_on_root = 1

# (str) Path to build directory (if empty, it will be created inside the current folder)
#build_dir = ./.buildozer
