@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

REM ============================================================
REM  ZHAOMU - Frontend launcher (bundled nginx)
REM    http://localhost:3000   main frontend
REM    http://localhost:3001   RAG admin frontend
REM
REM  Prerequisites:
REM    1. Both frontends built: frontend\dist and
REM       RAG-Knowledge-System\frontend\dist
REM       build: cd frontend ^&^& npm install ^&^& npm run build
REM    2. Backends running: 8081 Java, 5000 Python AI, 8002 RAG
REM
REM  Usage:
REM    start-nginx.bat           start
REM    start-nginx.bat stop      stop
REM    start-nginx.bat reload    reload config
REM    start-nginx.bat status    show port status
REM ============================================================

cd /d "%~dp0"

set "NGX=%~dp0nginx.exe"
set "CONF=%~dp0conf\nginx.conf"
set "ACTION=%~1"
if "%ACTION%"=="" set "ACTION=start"

if not exist "%NGX%" (
    echo [ERROR] nginx.exe not found: %NGX%
    goto :fail
)

if /i "%ACTION%"=="stop"   goto :do_stop
if /i "%ACTION%"=="reload" goto :do_reload
if /i "%ACTION%"=="status" goto :do_status

REM ---------------- START ----------------

echo.
echo ==========================================
echo   ZHAOMU  -  frontend start
echo ==========================================
echo.

set "MISSING=0"

if not exist "..\..\frontend\dist\index.html" (
    echo [MISS] frontend\dist\index.html
    echo        build: cd frontend ^&^& npm install ^&^& npm run build
    set "MISSING=1"
) else (
    echo [OK]   main frontend dist found
)

if not exist "..\..\RAG-Knowledge-System\frontend\dist\index.html" (
    echo [MISS] RAG-Knowledge-System\frontend\dist\index.html
    echo        build: cd RAG-Knowledge-System\frontend ^&^& npm install ^&^& npm run build
    set "MISSING=1"
) else (
    echo [OK]   RAG admin dist found
)

if "!MISSING!"=="1" (
    echo.
    echo [ERROR] Build output missing. nginx only serves, it does not build.
    goto :fail
)

echo.
call :gen_token "..\..\backend\.env" "conf\ai-service-token.conf" "AI 5000"
call :gen_token "..\..\RAG-Knowledge-System\backend\.env" "conf\rag-service-token.conf" "RAG 8002"

if exist "logs\nginx.pid" (
    echo.
    echo [nginx] existing instance detected, stopping first...
    "%NGX%" -s stop -p "%~dp0" -c "%CONF%" >nul 2>&1
    timeout /t 2 /nobreak >nul
    del /q "logs\nginx.pid" >nul 2>&1
)

REM ---- ensure runtime dirs exist (logs/temp are gitignored, absent after clone) ----
if not exist "logs" mkdir "logs" >nul 2>&1
if not exist "temp" mkdir "temp" >nul 2>&1

REM ---- check ports ----
set "BUSY=0"
for %%P in (3000 3001) do (
    netstat -ano | findstr /R /C:"LISTENING" | findstr /C:":%%P " >nul 2>&1
    if !errorlevel! equ 0 (
        echo [WARN] port %%P already in use
        set "BUSY=1"
    )
)
if "!BUSY!"=="1" (
    echo        check: netstat -ano ^| findstr :3000
    echo.
)

echo [nginx] testing config...
"%NGX%" -t -p "%~dp0" -c "%CONF%"
if errorlevel 1 (
    echo [ERROR] config invalid, see output above.
    goto :fail
)

echo.
echo [nginx] starting...
start "ZHAOMU nginx" /min "%NGX%" -p "%~dp0" -c "%CONF%" -g "daemon off;"

timeout /t 3 /nobreak >nul

echo.
call :port_state 3000
call :port_state 3001
echo.
echo   main frontend   http://localhost:3000
echo   RAG admin       http://localhost:3001
echo.
echo   stop   : start-nginx.bat stop
echo   reload : start-nginx.bat reload
echo ==========================================
echo.
goto :eof

REM ---------------- STOP ----------------
:do_stop
echo [nginx] stopping...
"%NGX%" -s stop -p "%~dp0" -c "%CONF%" >nul 2>&1
timeout /t 2 /nobreak >nul
del /q "logs\nginx.pid" >nul 2>&1
taskkill /FI "WINDOWTITLE eq ZHAOMU nginx*" /F >nul 2>&1
call :port_state 3000
call :port_state 3001
goto :eof

REM ---------------- RELOAD ----------------
:do_reload
echo [nginx] reloading...
"%NGX%" -s reload -p "%~dp0" -c "%CONF%"
goto :eof

REM ---------------- STATUS ----------------
:do_status
call :port_state 3000
call :port_state 3001
goto :eof

:fail
echo.
pause
exit /b 1

REM ---------------- HELPERS ----------------
REM  Always write the include file, even without a token.
REM  nginx fails to start with "[emerg] CreateFile() ... failed" if an
REM  included file is missing, so an empty placeholder is required.
:gen_token
set "ENVFILE=%~1"
set "OUTFILE=%~2"
set "LABEL=%~3"
set "TOKEN="

if not exist "%ENVFILE%" (
    echo # %LABEL%: .env not found, token not injected > "%OUTFILE%"
    echo [WARN] %LABEL : %ENVFILE% not found, wrote empty placeholder
    exit /b 0
)

for /f "usebackq tokens=1,* delims==" %%A in (`findstr /B /C:"SERVICE_TOKEN=" "%ENVFILE%"`) do set "TOKEN=%%B"

if "!TOKEN!"=="" (
    echo # %LABEL%: SERVICE_TOKEN empty, token not injected > "%OUTFILE%"
    echo [WARN] %LABEL : SERVICE_TOKEN empty, wrote empty placeholder
    exit /b 0
)

set "TOKEN=!TOKEN:"=!"
> "%OUTFILE%" echo proxy_set_header X-Service-Token "!TOKEN!";
echo [OK]   %LABEL : wrote %OUTFILE%
exit /b 0

:port_state
set "P=%~1"
netstat -ano | findstr /R /C:"LISTENING" | findstr /C:":%P% " >nul 2>&1
if !errorlevel! equ 0 (
    echo [OK]   port %P% listening   http://localhost:%P%
) else (
    echo [FAIL] port %P% not listening
)
exit /b 0
