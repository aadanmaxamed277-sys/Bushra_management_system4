@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (echo Python lama helin. Rakib Python 3 oo dooro Add Python to PATH.& pause& exit /b)
py -m pip install -r requirements.txt
if errorlevel 1 (echo Rakibiddu way fashilantay.& pause& exit /b)
py app.py
pause
