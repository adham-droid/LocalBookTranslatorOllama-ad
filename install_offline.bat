@echo off
chcp 65001 >nul
title Install Offline Requirements - Book Translator AI
color 0A

cd /d "%~dp0"

echo ============================================================
echo   Offline Installer - Book Translator AI
echo ============================================================
echo.

REM --- Check Python ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH.
    echo         Install Python 3.10 or 3.13 first.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [INFO] Detected Python: %PYVER%

REM --- Select wheel folder based on Python version ---
echo %PYVER% | findstr /C:"3.10" >nul
if not errorlevel 1 (
    set "WHEEL_DIR=requirements offline\py310"
    goto :found
)
echo %PYVER% | findstr /C:"3.13" >nul
if not errorlevel 1 (
    set "WHEEL_DIR=requirements offline\py313"
    goto :found
)

echo.
echo [ERROR] Unsupported Python version: %PYVER%
echo         This offline folder only contains wheels for:
echo             - Python 3.10
echo             - Python 3.13
echo         Please install one of these versions.
pause
exit /b 1

:found
echo [INFO] Using wheels from: %WHEEL_DIR%
if not exist "%WHEEL_DIR%" (
    echo [ERROR] Wheel folder not found: %WHEEL_DIR%
    echo         Make sure you copied the "requirements offline" folder.
    pause
    exit /b 1
)

REM --- Offline install (no internet) ---
echo.
echo [INFO] Installing packages offline...
python -m pip install ^
    --no-index ^
    --find-links "%WHEEL_DIR%" ^
    -r requirements-web.txt

if errorlevel 1 (
    echo.
    echo [ERROR] Installation failed.
    echo         Check that all .whl files are present in "%WHEEL_DIR%".
    pause
    exit /b 1
)

echo.
echo [OK] All packages installed successfully.
echo.
pause