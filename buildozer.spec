[app]
title = ChatApp
package.name = chatapp
package.domain = org.example
source.dir = .
source.include_exts = py,png
icon.filename = %(source.dir)s/icon.png
version = 1.0
requirements = python3,kivy,arabic_reshaper,python-bidi
orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE

[buildozer]
log_level = 2
warn_on_root = 1
