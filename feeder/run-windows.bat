@echo off
rem Windows, real data from this PC.
rem   run-windows.bat                  finds the screen by itself (or uses "port" from config.json)
rem   run-windows.bat COM5             another port
rem   run-windows.bat --debug          also print every frame sent and byte received
rem   run-windows.bat list             list the serial ports
rem   run-windows.bat sources          list adapters, drives and sensors for config.json
setlocal
cd /d "%~dp0"
call "%~dp0_python.bat" || exit /b 1

if /i "%~1"=="list" (
    "%PY%" nasdash.py --list-ports
    exit /b 0
)
if /i "%~1"=="sources" (
    "%PY%" nasdash.py --list-sources
    exit /b 0
)
set "ARGS="
set "ARG1=%~1"
if /i "%ARG1:~0,3%"=="COM" (
    set "ARGS=--port %ARG1%"
    shift
)
:collect
if "%~1"=="" goto run
set "ARGS=%ARGS% %1"
shift
goto collect
:run
echo Using %PY%
"%PY%" nasdash.py %ARGS%
