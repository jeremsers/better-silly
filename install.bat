@echo off
rem Installation double-clic : voir install.ps1 (options : -Yes, -NoComfy)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
pause
