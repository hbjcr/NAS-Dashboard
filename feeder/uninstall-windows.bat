@echo off
rem Uninstalls the dashboard: stops it, removes its sign-in tasks and log, then asks whether to also delete
rem config.json and remove LibreHardwareMonitor and the PawnIO driver.
rem   uninstall-windows.bat --yes     removes everything without asking
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%* ' -Verb RunAs"
    exit /b
)
setlocal
cd /d "%~dp0"
call "%~dp0_python.bat" || (pause & exit /b 1)
"%PY%" nasdash.py --uninstall %*
echo.
pause
