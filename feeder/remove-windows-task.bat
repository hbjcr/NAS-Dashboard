@echo off
rem Stops the dashboard feeder and removes its sign-in task.
schtasks /end /tn "NAS Dashboard" >nul 2>&1
schtasks /delete /f /tn "NAS Dashboard"
