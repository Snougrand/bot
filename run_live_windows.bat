@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Virtual environment was not found. Run setup_windows.bat first.
  pause
  exit /b 1
)
echo Starting Minecraft bot in LIVE mode. Focus Minecraft within 3 seconds...
.venv\Scripts\python.exe -m minecraft_desktop_bot.main --live --autostart
pause
endlocal
