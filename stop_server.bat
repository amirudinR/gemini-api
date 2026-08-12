@echo off
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*gemini_web2api*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
