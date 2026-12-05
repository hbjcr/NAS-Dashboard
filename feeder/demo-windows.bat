@echo off
rem Windows debugging: sends simulated stats to the screen.
rem   demo-windows.bat                 demo data on COM3 (the default port below)
rem   demo-windows.bat COM5            demo data on another port
rem   demo-windows.bat COM3 --debug    ... and print every frame sent and byte received
rem   demo-windows.bat list            list the serial ports
setlocal
set DEFAULT_PORT=COM3
cd /d "%~dp0"

rem Find ONE Python and use it for everything (installing pyserial and running the script).
rem "py nasdash.py" would follow the script's #! line and could pick a different Python.
set "PY="
for /f "delims=" %%i in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY for /f "delims=" %%i in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY (
    echo Python 3 was not found. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
    exit /b 1
)

"%PY%" -c "import serial" 2>nul || "%PY%" -m pip install -r requirements.txt
"%PY%" -c "import serial" 2>nul || (
    echo pyserial could not be installed for %PY%
    exit /b 1
)

if /i "%~1"=="list" (
    "%PY%" nasdash.py --list-ports
    exit /b 0
)
set PORT=%DEFAULT_PORT%
set ARG1=%~1
if /i "%ARG1:~0,3%"=="COM" (
    set PORT=%ARG1%
    shift
)
echo Using %PY%
"%PY%" nasdash.py --demo --port %PORT% %1 %2 %3 %4
