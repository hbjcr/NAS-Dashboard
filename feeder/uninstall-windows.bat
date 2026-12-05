@echo off
rem Stops the dashboard and removes its sign-in tasks (LibreHardwareMonitor and PawnIO stay installed).
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
setlocal
cd /d "%~dp0"
call "%~dp0_python.bat" || (pause & exit /b 1)
"%PY%" nasdash.py --uninstall
echo.
pause
