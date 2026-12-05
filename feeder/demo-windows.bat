@echo off
rem Windows, simulated data (tests the screen without any sensors).
rem   demo-windows.bat [COMn] [--debug]   same options as run-windows.bat
call "%~dp0run-windows.bat" %* --demo
