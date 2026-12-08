@echo off
cd /d "%~dp0"
python web\run.py --choose
if errorlevel 1 pause
