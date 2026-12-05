@echo off
rem Starts the dashboard feeder automatically when you sign in to Windows (no console window).
rem Settings come from config.json in this folder; messages go to nasdash.log in this folder.
rem Remove it again with remove-windows-task.bat.
setlocal
cd /d "%~dp0"
call "%~dp0_python.bat" || exit /b 1
if not exist "%~dp0config.json" (
    echo config.json not found: copy config.windows.example.json to config.json and edit it first.
    exit /b 1
)
schtasks /create /f /tn "NAS Dashboard" /sc onlogon /rl limited ^
  /tr "\"%PYW%\" \"%~dp0nasdash.py\" --log \"%~dp0nasdash.log\"" || exit /b 1
schtasks /run /tn "NAS Dashboard" >nul
echo The "NAS Dashboard" task is installed and running. It starts again every time you sign in.
echo Log: %~dp0nasdash.log
