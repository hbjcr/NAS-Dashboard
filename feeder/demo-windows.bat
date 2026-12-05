@echo off
rem Windows debugging: sends simulated stats to the screen.
rem   demo-windows.bat                 demo data on COM3 (the default port below)
rem   demo-windows.bat COM5            demo data on another port
rem   demo-windows.bat COM3 --debug    ... and print every frame sent and byte received
rem   demo-windows.bat list            list the serial ports
set DEFAULT_PORT=COM3
cd /d "%~dp0"
py -c "import serial" 2>nul || py -m pip install -r requirements.txt
if /i "%~1"=="list" (
    py nasdash.py --list-ports
    exit /b 0
)
set PORT=%DEFAULT_PORT%
set ARG1=%~1
if /i "%ARG1:~0,3%"=="COM" (
    set PORT=%ARG1%
    shift
)
py nasdash.py --demo --port %PORT% %1 %2 %3 %4
