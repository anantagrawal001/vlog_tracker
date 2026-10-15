@echo off
setlocal
set "D=%~dp0"
for %%I in ("%D%.") do set "D=%%~fI"
cd /d "%D%"
if exist "%D%\dist\IndiaVlogTracker.exe" (
    start "India Vlog Tracker" "%D%\dist\IndiaVlogTracker.exe"
    exit /b 0
)
title India Vlog Tracker v3
color 0A

echo.
echo  ========================================
echo   India Vlog Tracker v3.0
echo  ========================================
echo.

:: Prefer local venv if present
set "PYTHON=python"
if exist "%D%\.venv\Scripts\python.exe" set "PYTHON=%D%\.venv\Scripts\python.exe"

:: Check Python
"%PYTHON%" --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found!
    echo  Download: https://python.org/downloads
    echo  Tick "Add Python to PATH" during install
    pause & exit /b 1
)

:: Check server.py
if not exist "%D%\server.py" (
    echo  ERROR: server.py not found!
    echo  Keep START.bat in same folder as server.py
    pause & exit /b 1
)

:: Install Flask if needed
"%PYTHON%" -c "import flask, waitress" >nul 2>&1
if errorlevel 1 (
    echo  Installing server packages (one time only)...
    "%PYTHON%" -m pip install flask waitress --quiet
)

:: Get local IP
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4" ^| findstr /v "127" ^| findstr /v "Tunnel"') do (
    set LIP=%%a
    goto :gotip
)
:gotip
set LIP=%LIP: =%

:: Start server
echo  Starting server...
start "VlogServer" cmd /k "\"%PYTHON%\" \"%D%\server.py\""
timeout /t 4 /nobreak >nul

:: Open browser on laptop
start http://localhost:5001

cls
echo.
echo  ========================================
echo   India Vlog Tracker v3.0 - RUNNING
echo  ========================================
echo.
echo   LAPTOP (open now): http://localhost:5001
echo.
echo   SAME WIFI PHONE  : http://%LIP%:5001
echo.
echo   AWAY FROM HOME  : Connect your direct WireGuard VPN,
echo                     then open http://10.77.0.1:5001
echo                     See README.md for one-time setup.
echo.
echo   Login code is shown in the VlogServer window.
echo.
echo  ========================================
echo.
echo  To STOP: Close VlogServer window
echo.
pause
