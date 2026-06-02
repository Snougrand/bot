@echo off
setlocal
cd /d "%~dp0"
py -3.11 -m venv .venv
if errorlevel 1 (
  echo Failed to create venv with py -3.11. Trying plain python...
  python -m venv .venv
)
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
echo.
echo Setup finished. To run the real bot, double-click run_live_windows.bat or run:
echo .venv\Scripts\python.exe -m minecraft_desktop_bot.main --live --autostart
endlocal
