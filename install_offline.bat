@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -c "import sys; assert sys.version_info[:2] in ((3,10),(3,13))" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Install Python 3.10 or 3.13, or check the existing .venv.
    pause
    exit /b 1
)
for /f %%v in ('"%PYTHON%" -c "import sys; print('py'+str(sys.version_info.major)+str(sys.version_info.minor))"') do set "WHEEL_TAG=%%v"
set "WHEEL_DIR=requirements offline\%WHEEL_TAG%"
if not exist "%WHEEL_DIR%\" (
    echo [ERROR] Offline wheel directory missing: %WHEEL_DIR%
    pause
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip --isolated --disable-pip-version-check install --no-index --only-binary=:all: --find-links "%WHEEL_DIR%" -r requirements-web.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip --isolated --disable-pip-version-check check
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,jinja2,multipart,aiofiles,fitz,PIL,requests,pydantic"
if errorlevel 1 goto failed
echo [OK] Local dependencies installed. Run start.bat.
pause
exit /b 0
:failed
echo [ERROR] Offline installation or verification failed. Check local wheels.
echo No online fallback is performed.
pause
exit /b 1
