@echo off
chcp 65001 >nul
title Download Offline Requirements - Book Translator AI
color 0E

cd /d "%~dp0"

echo ============================================================
echo   Downloading all dependencies for offline install
echo   Target: Python 3.10 AND Python 3.13 (Windows x64)
echo ============================================================
echo.

REM --- Check Python ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [INFO] Current Python: %PYVER%
echo.

REM --- Ensure pip, setuptools, wheel are present (needed for download) ---
python -m pip install --upgrade pip setuptools wheel >nul 2>&1

REM --- Create folders ---
if not exist "requirements offline\py310" mkdir "requirements offline\py310"
if not exist "requirements offline\py313" mkdir "requirements offline\py313"

REM ============================================================
REM  Download for Python 3.10 (Windows x64)
REM ============================================================
echo [1/2] Downloading wheels for Python 3.10 (win_amd64)...
python -m pip download ^
    -r requirements-web.txt ^
    -d "requirements offline\py310" ^
    --only-binary=:all: ^
    --python-version 310 ^
    --platform win_amd64 ^
    --implementation cp ^
    --abi cp310

if errorlevel 1 (
    echo.
    echo [ERROR] Download for Python 3.10 failed.
    echo        Check your internet connection and try again.
    pause
    exit /b 1
)
echo [OK] Python 3.10 wheels saved.
echo.

REM ============================================================
REM  Download for Python 3.13 (Windows x64)
REM ============================================================
echo [2/2] Downloading wheels for Python 3.13 (win_amd64)...
python -m pip download ^
    -r requirements-web.txt ^
    -d "requirements offline\py313" ^
    --only-binary=:all: ^
    --python-version 313 ^
    --platform win_amd64 ^
    --implementation cp ^
    --abi cp313

if errorlevel 1 (
    echo.
    echo [ERROR] Download for Python 3.13 failed.
    echo        Check your internet connection and try again.
    pause
    exit /b 1
)
echo [OK] Python 3.13 wheels saved.
echo.

echo ============================================================
echo   Done!
echo   Offline folder: requirements offline\
echo   Copy this folder to the offline machine and run:
echo       install_offline.bat
echo ============================================================
echo.
pause