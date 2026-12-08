@echo off
cd /d "%~dp0"
call start.bat --choose
exit /b %ERRORLEVEL%
