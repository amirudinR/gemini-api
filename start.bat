@echo off
cd /d "%~dp0"
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /c:":8082" ^| findstr /c:"LISTENING"') do taskkill /f /pid %%p >nul 2>&1
timeout /t 1 >nul
start "" /b cmd /c "py -m gemini_web2api > server.log 2> server.err.log"
echo gemini-api starting at http://127.0.0.1:8082/v1 ...
echo logs: server.log / server.err.log
