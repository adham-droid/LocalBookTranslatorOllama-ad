@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
py -3.13 scripts\preview_setup.py install
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
