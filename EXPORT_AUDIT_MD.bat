@echo off
setlocal
rem Export One-Click du pack de transmission d'audit Markdown (fichier unique autonome)
rem Double-clic depuis l'Explorateur Windows : genere TRANSMISSION_<timestamp>.md + TRANSMISSION_LATEST.md
rem dans tech_specs\audit\v2.0.0-civilizational-seed\ (0 Mo VRAM).
rem
rem Exemples CLI :
rem   EXPORT_AUDIT_MD.bat
rem   EXPORT_AUDIT_MD.bat -Version v2.0.0-civilizational-seed -NoOpenReport

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run_v2.ps1" -Mode export-md %*
set "EXIT_CODE=%ERRORLEVEL%"

if "%~1"=="" (
    echo.
    pause
) else if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERREUR] L'export Markdown s'est termine avec le code %EXIT_CODE%.
    pause
)

exit /b %EXIT_CODE%
