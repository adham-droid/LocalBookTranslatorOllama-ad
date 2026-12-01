@echo off
chcp 65001 >nul
title Book Translator AI - Web UI
color 0B

REM --- Move to the folder containing this .bat ---
cd /d "%~dp0"

echo ============================================================
echo   Book Translator AI  -  Web UI Launcher
echo ============================================================
echo.

REM --- Check Python ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH.
    echo Please install Python 3.10+ and add it to PATH.
    echo.
    pause
    exit /b 1
)

REM --- Ensure requirements are installed ---
python -c "import fastapi, uvicorn, jinja2, multipart, aiofiles" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing web requirements...
    python -m pip install --disable-pip-version-check -r requirements-web.txt
    if errorlevel 1 (
        echo.
        echo [ERROR] Failed to install requirements.
        pause
        exit /b 1
    )
)

REM --- Open browser after a 3-second delay (server needs a moment) ---
start "" /min cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000"

echo.
echo [OK] Starting server...
echo      Browser will open at http://127.0.0.1:8000
echo      Press Ctrl+C in this window to stop.
echo.

REM --- Run the web app (blocking) ---
python web\run.py

echo.
echo Server stopped.
pause