@echo off
rem Windows debugging: sends simulated stats to the screen.
rem   demo-windows.bat COM5            run with demo data on COM5
rem   demo-windows.bat COM5 --debug    ... and print every frame sent and byte received
rem   demo-windows.bat                 list the serial ports
cd /d "%~dp0"
py -c "import serial" 2>nul || py -m pip install pyserial
if "%~1"=="" (
    py nasdash.py --list-ports
    echo.
    echo Usage: demo-windows.bat COMn [--debug]
    exit /b 0
)
set PORT=%~1
shift
py nasdash.py --demo --port %PORT% %1 %2 %3 %4
