@echo off
rem Shared by the other .bat files: finds ONE Python 3, installs requirements.txt into it, and sets PY / PYW.
rem (Running "py nasdash.py" would follow the script's #! line and could start a different Python.)
set "PY="
for /f "delims=" %%i in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY for /f "delims=" %%i in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY (
    echo Python 3 was not found. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
    exit /b 1
)
"%PY%" -c "import serial, psutil" 2>nul || "%PY%" -m pip install -q --disable-pip-version-check -r "%~dp0requirements.txt"
"%PY%" -c "import serial, psutil" 2>nul || (
    echo The packages in requirements.txt could not be installed for %PY%
    exit /b 1
)
rem pythonw.exe = the same Python without a console window (for the startup task)
set "PYW=%PY:python.exe=pythonw.exe%"
exit /b 0
