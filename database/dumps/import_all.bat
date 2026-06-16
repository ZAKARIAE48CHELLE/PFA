@echo off
SETLOCAL EnableDelayedExpansion

echo ====================================================
echo   AuraMarket — Importing All Datasets (Databases)
echo ====================================================
echo.

:: Set dump directory
SET DUMP_DIR=%~dp0latest

if not exist "%DUMP_DIR%" (
    echo [ERROR] The dump directory '%DUMP_DIR%' does not exist.
    echo Please make sure you have the 'latest' folder containing the SQL dumps.
    pause
    exit /b 1
)

:: Check if postgres container is running
docker ps -q -f name=auramarket-postgres > nul
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] The container 'auramarket-postgres' is not running.
    echo Starting the postgres container...
    docker start auramarket-postgres
    timeout /t 5 > nul
    
    docker ps -q -f name=auramarket-postgres > nul
    if !ERRORLEVEL! NEQ 0 (
        echo [ERROR] Could not start 'auramarket-postgres'. Please start docker and try again.
        pause
        exit /b 1
    )
)

:: Databases to import
SET DATABASES=auramarket_auth auramarket_product auramarket_negotiation auramarket_audit

for %%d in (%DATABASES%) do (
    if exist "%DUMP_DIR%\%%d.sql" (
        echo [IMPORTING] %%d from latest\%%d.sql ...
        docker exec -i -e PGPASSWORD=1708 auramarket-postgres psql -U postgres -d postgres < "%DUMP_DIR%\%%d.sql"
        if !ERRORLEVEL! EQU 0 (
            echo [SUCCESS] Imported %%d successfully.
        ) else (
            echo [FAILED] Failed to import %%d.
        )
    ) else (
        echo [WARNING] Dump file '%DUMP_DIR%\%%d.sql' not found. Skipping.
    )
    echo.
)

echo ====================================================
echo   Import Completed Successfully!
echo ====================================================
pause
