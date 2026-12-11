
[app]

title = NYX AI
package.name = nyxai
package.domain = org.nyxai

source.dir = .
source.include_exts = py,json,png,jpg,kv

version = 1.0

requirements = python3,kivy,requests

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 35
android.minapi = 23
android.archs = arm64-v8a
android.build_tools_version = 35.0.0

[buildozer]

log_level = 2
warn_on_root = 1
