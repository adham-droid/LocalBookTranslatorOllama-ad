@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -c "import fastapi,uvicorn,jinja2,multipart,aiofiles,fitz,PIL,requests,pydantic" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Local Python or dependencies missing. Run install_offline.bat first.
    echo No internet installation will be attempted.
    pause
    exit /b 1
)
echo Open http://127.0.0.1:8000 in your browser.
"%PYTHON%" web\run.py %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
