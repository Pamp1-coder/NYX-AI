[app]
title = NYX AI
package.name = nyxai
package.domain = org.nyxai

source.dir = .
source.include_exts = py,json,png,jpg,jpeg,kv

version = 1.0

requirements = python3,kivy==2.3.0,urllib3,chardet,idna,certifi,android,cython==0.29.36
android.minapi = 24

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.build_tools_version = 35.0.0
android.accept_sdk_license = True
android.allow_backup = True
android.debug_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 1
