@echo off
REM Launch Chrome with remote debugging so gemini-api can connect to YOUR
REM existing Chrome session (same profile, same logged-in accounts).
REM Close Chrome first, then run this. Reuse for every login session.
set PORT=9222
if not "%1"=="" set PORT=%1
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=%PORT% --user-data-dir="%LOCALAPPDATA%\Google\Chrome\User Data"
echo Chrome started with remote debugging on port %PORT%.
echo Keep this Chrome window open; gemini-api will open login tabs in it.
