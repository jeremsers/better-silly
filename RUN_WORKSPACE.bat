@echo off
setlocal
rem Lanceur One-Click Monorepo v2.1.0 (packages, rpg_engine, exocortex, audits & handoff)
rem Exemples :
rem   RUN_WORKSPACE.bat
rem   RUN_WORKSPACE.bat -Mode boundaries
rem   RUN_WORKSPACE.bat -Mode pytest
rem   RUN_WORKSPACE.bat -Mode exocortex
rem   RUN_WORKSPACE.bat -Mode e2e
rem   RUN_WORKSPACE.bat -Mode dry-run
rem   RUN_WORKSPACE.bat -Mode audit-v21-s2
rem   RUN_WORKSPACE.bat -Mode audit-v21-s3
rem   RUN_WORKSPACE.bat -Mode audit-v21-s4
rem   RUN_WORKSPACE.bat -Mode handoff
rem   RUN_WORKSPACE.bat -Mode export-md -SprintDir roadmap\v2\v2.1\sprint_3_exocortex_compiler

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run_v2.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"

if "%~1"=="" (
    echo.
    pause
) else if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERREUR] Le lanceur workspace s'est termine avec le code %EXIT_CODE%.
    pause
)

exit /b %EXIT_CODE%
