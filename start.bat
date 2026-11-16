@echo off
rem Lanceur double-clic : voir start.ps1 (options : -NoComfy, -NoLlama, -NoBrowser, -Stop)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
