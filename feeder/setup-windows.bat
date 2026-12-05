@echo off
rem One-step setup on Windows: double-click it (it asks for administrator rights).
rem Installs what's missing (Python packages, the PawnIO driver, LibreHardwareMonitor with its web server),
rem detects the hardware, writes config.json and starts the dashboard at every sign-in.
rem Run it again any time; your config.json settings are kept.   Remove: uninstall-windows.bat
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
setlocal
cd /d "%~dp0"
call "%~dp0_python.bat" || (pause & exit /b 1)
"%PY%" nasdash.py --setup
echo.
pause
