@echo off
SETLOCAL EnableDelayedExpansion

echo ====================================================
echo   AuraMarket — Exporting All Datasets (Databases)
echo ====================================================
echo.

:: Set output directory
SET DUMP_DIR=%~dp0latest
IF NOT EXIST "%DUMP_DIR%" (
    mkdir "%DUMP_DIR%"
)

echo Exporting to directory: %DUMP_DIR%
echo.

:: Check if postgres container is running
docker ps -q -f name=auramarket-postgres > nul
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] The container 'auramarket-postgres' is not running.
    echo Please make sure docker is running and run: docker start auramarket-postgres
    exit /b 1
)

:: Databases to export
SET DATABASES=auramarket_auth auramarket_product auramarket_negotiation auramarket_audit

for %%d in (%DATABASES%) do (
    echo [EXPORTING] %%d ...
    docker exec -e PGPASSWORD=1708 auramarket-postgres pg_dump -U postgres -d %%d --clean --if-exists --create --insert > "%DUMP_DIR%\%%d.sql"
    if !ERRORLEVEL! EQU 0 (
        echo [SUCCESS] Exported %%d to latest\%%d.sql
    ) else (
        echo [FAILED] Failed to export %%d
    )
    echo.
)

echo ====================================================
echo   Export Completed Successfully!
echo ====================================================
echo You can find the SQL dump files in: %DUMP_DIR%
pause
