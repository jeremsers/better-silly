@echo off
setlocal
rem Lanceur One-Click v2.0.0 (double-clic depuis l'Explorateur ou appel CLI)
rem Exemples :
rem   RUN_V2_AUDIT.bat
rem   RUN_V2_AUDIT.bat -Mode dry-run
rem   RUN_V2_AUDIT.bat -Mode pytest
rem   RUN_V2_AUDIT.bat -Mode e2e
rem   RUN_V2_AUDIT.bat -Mode audit-v21-s2
rem   RUN_V2_AUDIT.bat -Mode audit-cpu -Embedder bge_m3
rem   RUN_V2_AUDIT.bat -Mode audit-gemma4 -KeepServers

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run_v2.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"

if "%~1"=="" (
    echo.
    pause
) else if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERREUR] Le lanceur s'est termine avec le code %EXIT_CODE%.
    pause
)

exit /b %EXIT_CODE%
