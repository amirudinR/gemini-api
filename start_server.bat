@echo off
cd /d "%~dp0"
"C:\Users\Amir\AppData\Local\Programs\Python\Python311\pythonw.exe" gemini_web2api.py > server.log 2> server.err.log
